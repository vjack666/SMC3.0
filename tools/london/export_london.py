#!/usr/bin/env python3
"""Compact, path-independent ICT 3.0 session snapshot exporter.

Reads ONLY the real output of ``ict.ict_chart`` (with an explicit causal
``cutoff``) and writes a compact, reproducible bundle.  No second engine, no
raw 80 MB OHLC dumps, no credentials, no wall-clock bytes.

CLI
---
    python export_london.py --root <PROJECT> --cutoff <UTC_EPOCH> \
        --date YYYY-MM-DD --out <SNAPSHOT_FOLDER> [--symbols EURUSD GBPJPY ...]

``--root`` may be supplied with the ``ICT3_ROOT`` environment variable.  The
module contains no hard-coded local user path.

Reproducibility
---------------
Every written byte is a pure function of (cutoff, London date, requested
symbols, engine output).  ``generated_at_utc`` defaults to ``cutoff``
(reproducible-builds ``SOURCE_DATE_EPOCH`` style) and can be overridden with
``--generated-at`` / ``ICT3_GENERATED_AT`` when a real export stamp is wanted.
Re-running with the same cutoff and data overwrites the same bytes.

The export validates bundle structure locally. Canonical publication is handled
by the daily runner after independent opening-bar and remote verification.
"""
from __future__ import annotations

import argparse
import hashlib
import gzip
import json
import os
import re
import subprocess
import sys
from datetime import date as date_cls, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

# --------------------------------------------------------------------------
# Deterministic constants (no local filesystem paths)
# --------------------------------------------------------------------------
BUNDLE_SCHEMA_VERSION = "ict3-london-snapshot/1.0"
SESSION_CAPTURE_SCHEMA_VERSION = "ict3-session-snapshot/1.0"
DEFAULT_FRAME = "M15"
PROFILE = ("M15", "H4", "H1", "D1")
TF_SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900, "M5": 300, "M1": 60}
STALE_TOLERANCE_SECONDS = 900          # one M15 bar of grace
CUTOFF_LOCAL_TIME = (8, 15)            # 08:15 Europe/London
SOURCE_REPOSITORY = "https://github.com/vjack666/SMC3.0"
PROVIDER = "MetaTrader5"
HASH_BASIS = (
    "SHA-256 and byte counts use LF-normalized text and original PNG/gzip bytes; "
    "the manifest excludes itself."
)
EXPECTED_MODE = "OBSERVE_ONLY_NO_ORDER"
MAX_COMPACT_BUNDLE_BYTES = 32_000_000
MAX_CAPTURE_ARTIFACT_BYTES = 32_000_000
CAPTURE_INSTRUMENT_FILES = (
    "capture.json", "render_spec.json", "auxiliary_inputs.json.gz",
    *(f"ohlc/{frame}.json.gz" for frame in PROFILE),
    *(f"charts/{frame}.png" for frame in PROFILE),
)


# --------------------------------------------------------------------------
# Small, dependency-free helpers
# --------------------------------------------------------------------------
def _zone(name):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        return None


def _last_sunday(year, month):
    if month == 12:
        last = date_cls(year, 12, 31)
    else:
        last = date_cls(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() + 1) % 7)


def _london_offset(utc_naive):
    """Britain offset in seconds at a UTC instant (BST last Sun Mar..Oct)."""
    year = utc_naive.year
    start = datetime(year, 3, _last_sunday(year, 3).day, 1, 0)
    end = datetime(year, 10, _last_sunday(year, 10).day, 1, 0)
    return 3600 if start <= utc_naive < end else 0


def _zoned_datetime(epoch, tzname):
    epoch = int(epoch)
    zone = _zone(tzname)
    if zone is not None:
        return datetime.fromtimestamp(epoch, zone)
    # Offline fallback for hosts without an IANA database.
    utc_naive = datetime.fromtimestamp(epoch, timezone.utc).replace(tzinfo=None)
    if tzname == "America/Guayaquil":
        fixed = timezone(timedelta(hours=-5), "GMT-05")
        return datetime.fromtimestamp(epoch, fixed)
    offset = _london_offset(utc_naive)
    fixed = timezone(timedelta(seconds=offset), "BST" if offset else "GMT")
    return datetime.fromtimestamp(epoch, fixed)


def zoned_iso(epoch, tzname):
    return _zoned_datetime(epoch, tzname).isoformat()


def iso_utc(epoch):
    if epoch is None:
        return None
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def real_utc(epoch, broker_offset):
    """MT5 epoch -> real UTC epoch. MT5 encodes broker-local time as epoch."""
    if epoch is None:
        return None
    return int(epoch) - int(broker_offset)


def expected_cutoff(london_date, tzname="Europe/London"):
    """UTC epoch for 08:15 on ``london_date`` in ``tzname`` (BST/GMT aware)."""
    y, m, d = (int(part) for part in london_date.split("-"))
    local = datetime(y, m, d, CUTOFF_LOCAL_TIME[0], CUTOFF_LOCAL_TIME[1])
    zone = _zone(tzname)
    if zone is not None:
        return int(local.replace(tzinfo=zone).timestamp())
    # Fallback: first guess UTC, then correct by the offset at that instant.
    guess = int(local.replace(tzinfo=timezone.utc).timestamp())
    return guess - _london_offset(datetime.fromtimestamp(guess, timezone.utc).replace(tzinfo=None))


def jsonable(obj):
    """Convert engine objects to JSON-safe values without changing semantics."""
    if isinstance(obj, (datetime, date_cls)):
        return obj.isoformat()
    if hasattr(obj, "item") and not isinstance(obj, (str, bytes, dict, list, tuple, set)):
        try:
            return obj.item()
        except Exception:
            pass
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (set, frozenset)):
        return sorted((jsonable(v) for v in obj), key=lambda x: repr(x))
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return str(obj)


def json_bytes(data):
    # Compact JSON: same fields, ~32% smaller than indent=2. Deterministic.
    text = json.dumps(jsonable(data), ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True) + "\n"
    return text.encode("utf-8")


def lf_normalize(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def artifact_hash_bytes(path: str, data: bytes) -> bytes:
    """Keep binary artifacts exact while preserving the existing text hash convention."""
    return data if path.endswith((".png", ".gz")) else lf_normalize(data)


def artifact_inventory(files):
    entries = []
    for path, raw in sorted(files.items()):
        data = artifact_hash_bytes(path, raw)
        entries.append({"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return entries


def safe_symbol(symbol):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(symbol))


def validate_external_capture(symbol, provider, route, provided, cutoff):
    """Validate the typed provider capture contract without reading another feed."""
    if not isinstance(provided, dict) or set(provided.get("analyses", {})) != set(PROFILE):
        raise ValueError("EXTERNAL_CAPTURE_ANALYSES_PROFILE_INVALID")
    capture = provided.get("capture")
    if not isinstance(capture, dict):
        raise ValueError("EXTERNAL_CAPTURE_MISSING")
    required = ("capture_id", "canonical_instrument", "provider", "provider_instrument",
                "source_revision", "engine_revision", "engine_cutoff", "time_basis",
                "clock_evidence", "digits", "tick_size", "candles")
    if any(capture.get(key) in (None, "") for key in required):
        raise ValueError("EXTERNAL_CAPTURE_PROVENANCE_INCOMPLETE")
    if capture["canonical_instrument"] != symbol:
        raise ValueError("EXTERNAL_CAPTURE_CANONICAL_SYMBOL_MISMATCH")
    if capture["provider"] != provider:
        raise ValueError("EXTERNAL_CAPTURE_PROVIDER_MISMATCH")
    expected_instrument = route.get("provider_instrument")
    if not expected_instrument or capture["provider_instrument"] != expected_instrument:
        raise ValueError("EXTERNAL_CAPTURE_PROVIDER_INSTRUMENT_MISMATCH")
    if capture["time_basis"] != "UTC_VERIFIED" or not (
            isinstance(capture["clock_evidence"], dict)
            and capture["clock_evidence"].get("verified") is True
            and capture["clock_evidence"].get("timestamp_semantics") == "UTC"):
        raise ValueError("EXTERNAL_CAPTURE_UTC_EVIDENCE_INVALID")
    if int(capture["engine_cutoff"]) != int(cutoff):
        raise ValueError("EXTERNAL_CAPTURE_CUTOFF_MISMATCH")
    if set(capture["candles"]) != set(PROFILE):
        raise ValueError("EXTERNAL_CAPTURE_CANDLE_PROFILE_INVALID")
    if int(capture["digits"]) < 0 or float(capture["tick_size"]) <= 0:
        raise ValueError("EXTERNAL_CAPTURE_PRICE_METADATA_INVALID")

    analyses = {tf: jsonable(provided["analyses"][tf]) for tf in PROFILE}
    from tools.london.chart_renderer import validate_ohlc_capture
    quality = validate_ohlc_capture(capture["candles"], cutoff, analyses,
                                    error_prefix="EXTERNAL_CAPTURE", exact_timeframe=True)
    normalized = dict(capture)
    normalized["analyses"] = analyses
    normalized["quality"] = {**quality, **capture.get("quality", {})}
    normalized["auxiliary_inputs"] = capture.get("auxiliary_inputs", {})
    normalized["source_revision"] = capture["source_revision"]
    return analyses, normalized


def sanitize_reason(exc):
    """Deterministic, path/credential-free description of a failure."""
    text = str(exc).strip().splitlines()[0] if str(exc) else ""
    text = re.sub(r"[A-Za-z]:[\\/][^\s]+", "<path>", text)
    text = re.sub(r"\d+\.\d+\.\d+\.\d+", "<host>", text)
    text = re.sub(r"\b\d{6,}\b", "<num>", text)
    return (type(exc).__name__ + ": " + text)[:240] if text else type(exc).__name__


# --------------------------------------------------------------------------
# Engine loading (real) -- no hard-coded local path
# --------------------------------------------------------------------------
def load_engine(root):
    """Import ``ict.ict_chart`` from ``root`` and return a uniform adapter."""
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise RuntimeError("ICT3 root is not a directory: %s" % root_path)
    sys.path.insert(0, str(root_path))
    import importlib
    ict = importlib.import_module("ict")
    instrumentos = importlib.import_module("motor_smc.instrumentos")
    diario = importlib.import_module("diario")
    try:
        app_revision = subprocess.run(
            ["git", "-C", str(root_path), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except Exception:
        app_revision = "unknown"
    return SimpleNamespace(
        ict_chart=ict.ict_chart,
        capture_profile=getattr(ict, "capture_profile", None),
        APP_REVISION=app_revision,
        REVISION=getattr(ict, "REVISION", "unknown"),
        PROFILE=tuple(getattr(ict, "PROFILE", PROFILE)),
        BAR_COUNT=getattr(ict, "BAR_COUNT", None),
        MT5_SYMBOLS=tuple(instrumentos.MT5_SYMBOLS),
        CATALOG=jsonable(getattr(instrumentos, "CATALOG", {})),
        config=getattr(diario, "config", lambda: {}),
        connection=diario.connection,
        mt5=diario.mt5,
        module=ict,
    )


# --------------------------------------------------------------------------
# Per-instrument document builders (all fields derived from engine output)
# --------------------------------------------------------------------------
def build_poi(symbol, results, primary):
    rows = {}
    for frame, result in results.items():
        for mark in result.get("marks", []) or []:
            try:
                rows[mark["id"]] = {
                    "id": mark["id"], "instrument": symbol,
                    "kind": mark.get("kind"), "origin_tf": mark.get("tf"),
                    "direction": mark.get("direction"),
                    "low": mark.get("low"), "high": mark.get("high"),
                    "opened_at": mark.get("open"), "opened_at_utc": iso_utc(mark.get("open")),
                    "confirmed_at": mark.get("confirmed"), "confirmed_at_utc": iso_utc(mark.get("confirmed")),
                    "first_touch_at": mark.get("touch"), "first_touch_at_utc": iso_utc(mark.get("touch")),
                    "related_to_ict3_event": mark.get("related", False),
                    "source": "engine.marks", "origin_frame_calls": frame,
                }
            except (KeyError, TypeError):
                continue
    for poi in primary.get("pois", []) or []:
        pid = poi.get("id") or poi.get("zone_id")
        if pid and pid not in rows:
            rows[pid] = dict(poi, instrument=symbol, source="engine.pois")
    events = (primary.get("ict3", {}) or {}).get("events", []) or []
    for event in events:
        for candidate in event.get("poi_candidates", []) or []:
            pid = candidate.get("zone_id")
            if not pid:
                continue
            row = rows.setdefault(pid, {
                "id": pid, "instrument": symbol, "kind": candidate.get("kind"),
                "origin_tf": None, "direction": candidate.get("direction"),
                "low": candidate.get("low"), "high": candidate.get("high"),
                "confirmed_at": candidate.get("confirmed_at"),
                "confirmed_at_utc": iso_utc(candidate.get("confirmed_at")),
                "first_touch_at": candidate.get("first_touch_at"),
                "first_touch_at_utc": iso_utc(candidate.get("first_touch_at")),
                "source": "engine.ict3.poi_candidates",
            })
            row.setdefault("linked_event_ids", []).append(event.get("event_id"))
            if event.get("primary_poi") == pid:
                row["primary_for_event"] = event.get("event_id")
    return {
        "instrument": symbol, "asof": primary.get("asof"), "asof_utc": iso_utc(primary.get("asof")),
        "engine_source": primary.get("source"),
        "engine_schema_version": (primary.get("ict3", {}) or {}).get("schema_version"),
        "count": len(rows),
        "note": ("POI are zones actually returned by the engine (marks/pois/event candidates). "
                 "The engine does not expose an independent per-zone lifecycle field; "
                 "no lifecycle flag is invented here. State transitions live in events.json."),
        "pois": [rows[k] for k in sorted(rows)],
    }


def build_liquidity(primary):
    liq = primary.get("daily_liquidity", {}) or {}
    levels = []
    for name in ("pdh", "pdl"):
        if name in liq and liq[name] is not None:
            levels.append({
                "name": name.upper(), "price": liq[name],
                "source_open": liq.get("source_open"), "source_open_utc": iso_utc(liq.get("source_open")),
                "session_open": liq.get("session_open"),
                "first_m15_open": liq.get(f"{name}_m15_open"),
                "first_m15_open_utc": iso_utc(liq.get(f"{name}_m15_open")),
                "origin_tf": "D1", "source": "engine.daily_liquidity",
            })
    friday = primary.get("friday_reference", {}) or {}
    for name in ("high", "low"):
        if name in friday and friday[name] is not None:
            levels.append({
                "name": f"LAST_FRIDAY_{name.upper()}", "price": friday[name],
                "source_open": friday.get("source_open"), "source_open_utc": iso_utc(friday.get("source_open")),
                "source_close": friday.get("source_close"), "source_close_utc": iso_utc(friday.get("source_close")),
                "origin_tf": "D1", "source": "engine.friday_reference",
            })
    for br in primary.get("ict3_breaks", []) or []:
        if br.get("level") is not None:
            levels.append({
                "name": br.get("level_name"), "price": br.get("level"),
                "direction": br.get("direction"),
                "source_open": br.get("source_open"), "source_open_utc": iso_utc(br.get("source_open")),
                "session_open": br.get("session_open"), "session_open_utc": iso_utc(br.get("session_open")),
                "signal_open": br.get("signal_open"), "signal_open_utc": iso_utc(br.get("signal_open")),
                "signal_close": br.get("signal_close"), "signal_close_utc": iso_utc(br.get("signal_close")),
                "state": br.get("state"), "event_id": br.get("event_id"), "strong": br.get("strong"),
                "origin_tf": "D1/M15", "source": "engine.ict3_breaks",
            })
    return {
        "instrument": primary.get("symbol"), "asof": primary.get("asof"),
        "asof_utc": iso_utc(primary.get("asof")), "daily": liq, "levels": levels,
        "daily_events": liq.get("events", []),
        "note": ("Only levels the engine actually exposes are published. PWH/PWL, PMH/PML, "
                 "BSL/SSL, equal highs/lows and session ranges are not native outputs; "
                 "they are not invented."),
    }


def build_events(primary):
    ict3 = primary.get("ict3", {}) or {}
    events = ict3.get("events", []) or []
    breaks = primary.get("ict3_breaks", []) or []
    timeline = []
    for event in events:
        transitions = [{
            "from": tr.get("from"), "to": tr.get("to"), "at": tr.get("at"),
            "at_utc": iso_utc(tr.get("at")), "reason": tr.get("reason"),
        } for tr in (event.get("transition_history", []) or [])]
        timeline.append({
            "event_id": event.get("event_id"), "level_name": event.get("level_name"),
            "level": event.get("level"), "direction": event.get("direction"),
            "observed_at": event.get("observed_at"), "observed_at_utc": iso_utc(event.get("observed_at")),
            "accept_time": event.get("accept_time"), "accept_time_utc": iso_utc(event.get("accept_time")),
            "retest_at": event.get("retest_at"), "retest_at_utc": iso_utc(event.get("retest_at")),
            "link_state": event.get("link_state"), "current_state": event.get("current_state"),
            "primary_poi": event.get("primary_poi"),
            "poi_candidate_ids": [c.get("zone_id") for c in (event.get("poi_candidates", []) or [])],
            "transitions": transitions, "wait_reason": event.get("wait_reason"),
            "pending_evidence": event.get("pending_evidence"),
            "entry_authorized": event.get("entry_authorized"),
            "mode": event.get("mode"),
        })
    return {
        "instrument": primary.get("symbol"), "asof": primary.get("asof"),
        "asof_utc": iso_utc(primary.get("asof")),
        "schema_version": ict3.get("schema_version"), "mode": ict3.get("mode"),
        "count": len(events), "events": events,
        "event_timeline": sorted(timeline, key=lambda x: x.get("observed_at") or 0),
        "break_studies": breaks, "load": ict3.get("load"),
        "note": ("Causal sequence produced by the engine. entry_authorized and mode "
                 "are copied verbatim from the engine and never altered."),
    }


def build_chart_objects(results, primary):
    zones = []
    for frame, result in results.items():
        for mark in result.get("marks", []) or []:
            zones.append({
                "object_id": mark.get("id"), "type": "zone", "tf": mark.get("tf"),
                "kind": mark.get("kind"), "direction": mark.get("direction"),
                "price_low": mark.get("low"), "price_high": mark.get("high"),
                "opened": mark.get("open"), "opened_utc": iso_utc(mark.get("open")),
                "confirmed": mark.get("confirmed"), "confirmed_utc": iso_utc(mark.get("confirmed")),
                "touch": mark.get("touch"), "touch_utc": iso_utc(mark.get("touch")),
                "related_to_event": mark.get("related", False), "source_frame": frame,
            })
    levels = build_liquidity(primary)["levels"]
    lines = [{
        "object_id": f"line:{lv['name']}:{lv.get('price')}", "type": "horizontal_line",
        "name": lv["name"], "price": lv.get("price"), "origin_tf": lv.get("origin_tf"),
        "source": lv.get("source"), "time": lv.get("source_open"), "time_utc": lv.get("source_open_utc"),
    } for lv in levels]
    markers = []
    for event in build_events(primary)["event_timeline"]:
        for label, key in (("observed", "observed_at"), ("accept", "accept_time"), ("retest", "retest_at")):
            if event.get(key):
                markers.append({
                    "object_id": f"event:{event['event_id']}:{label}", "type": "event_marker",
                    "event_id": event["event_id"], "label": label, "time": event[key],
                    "availability_at": event[key], "time_utc": event.get(key + "_utc"),
                    "price": event.get("level"), "origin_tf": "M15",
                    "state": event.get("current_state"),
                })
        for index, transition in enumerate(event.get("transitions", []) or []):
            when = transition.get("at")
            if when is None:
                continue
            markers.append({
                "object_id": f"event:{event['event_id']}:transition:{index}:{transition.get('to')}",
                "type": "event_transition", "event_id": event["event_id"],
                "label": transition.get("to"), "from_state": transition.get("from"),
                "to_state": transition.get("to"), "reason": transition.get("reason"),
                "time": when, "availability_at": when, "price": event.get("level"),
                "origin_tf": "M15",
            })
    structure_markers = []
    for frame, result in results.items():
        source = result.get("structure_events") or (result.get("structure", {}) or {}).get("events") or []
        if not isinstance(source, list):
            continue
        for item in source:
            # Only expose already identified motor events with their native
            # coordinates and stable IDs; this path does not detect structure.
            if not isinstance(item, dict) or item.get("type") not in ("BOS", "CHOCH"):
                continue
            if not item.get("event_id") or item.get("time") is None or item.get("price") is None:
                continue
            available = item.get("availability_at", item.get("time"))
            structure_markers.append({
                "object_id": str(item["event_id"]), "type": item["type"],
                "event_id": str(item["event_id"]), "label": item["type"],
                "time": item["time"], "availability_at": available,
                "price": item["price"], "origin_tf": item.get("origin_tf", frame),
            })
    return {
        "instrument": primary.get("symbol"), "asof": primary.get("asof"),
        "asof_utc": iso_utc(primary.get("asof")), "time_basis": primary.get("time_basis"),
        "last_closed_by_tf": primary.get("last_closed_by_tf"),
        "zones": zones, "horizontal_lines": lines, "event_markers": markers,
        "structure_markers": structure_markers,
        "structure_marker_support": "ENGINE_COORDINATES_ONLY; no independent BOS/CHOCH detector",
        "counts": {"zones": len(zones), "horizontal_lines": len(lines),
                   "event_markers": len(markers), "structure_markers": len(structure_markers)},
        "note": ("Reconstructible objects with price/time coordinates and stable IDs linking "
                 "events.json and poi.json. No full OHLC bars: the engine does not expose them."),
    }


def build_analysis(primary, results, cutoff, broker_offset=0, *, provider=PROVIDER,
                   capture=None):
    analysis = dict(primary)
    analysis["snapshot_cutoff_utc"] = int(cutoff)
    analysis["snapshot_cutoff_utc_iso"] = iso_utc(cutoff)
    if capture is not None and capture.get("time_basis") == "UTC_VERIFIED":
        analysis.update({
            "provider": provider,
            "canonical_instrument": capture.get("canonical_instrument", primary.get("symbol")),
            "provider_instrument": capture.get("provider_instrument", primary.get("symbol")),
            "capture_id": capture.get("capture_id"),
            "source_revision": capture.get("source_revision"),
            "engine_revision": capture.get("engine_revision", capture.get("source_revision")),
            "time_basis": "UTC",
            "engine_cutoff_utc": int(cutoff),
            "broker_clock_offset_seconds": 0,
            "offset_applied": False,
            "asof_real_utc": iso_utc(primary.get("asof")),
            "latest_closed_real_utc": iso_utc(primary.get("latest_closed")),
            "time_basis_note": ("All source candle open/close epochs are UTC per the verified "
                                "provider/API evidence; timestamps are copied directly without offset."),
            "clock_evidence": capture.get("clock_evidence"),
        })
    else:
        # Preserve the established legacy bundle interpretation verbatim.
        analysis["broker_clock_offset_seconds"] = int(broker_offset)
        analysis["asof_real_utc"] = iso_utc(real_utc(primary.get("asof"), broker_offset))
        analysis["latest_closed_real_utc"] = iso_utc(real_utc(primary.get("latest_closed"), broker_offset))
        analysis["time_basis_note"] = (
            "asof/latest_closed/last_closed_by_tf are MT5 encoded-clock epochs. "
            "Real UTC = value - broker_clock_offset_seconds."
        )
    analysis["exported_frames"] = {
        frame: {
            "latest_closed": res.get("latest_closed"),
            "marks": len(res.get("marks", []) or []),
            "enabled": res.get("enabled", True),
        } for frame, res in results.items()
    }
    analysis["export_note"] = "Verbatim engine output; policy and authorization fields are not modified."
    return analysis


def md_instrument(symbol, primary, poi, liquidity, events, chart, broker_offset=0,
                  session="london_0815", *, provider=PROVIDER, capture=None):
    ict3 = primary.get("ict3", {}) or {}
    regime = primary.get("regime", {}) or {}
    lines = []
    add = lines.append
    add(f"# {symbol} - ICT 3.0 {session} snapshot\n")
    verified_utc = capture is not None and capture.get("time_basis") == "UTC_VERIFIED"
    if verified_utc:
        add(f"> Provider `{provider}` capture `{capture.get('capture_id')}`; "
            f"engine revision `{capture.get('engine_revision', capture.get('source_revision'))}`. "
            f"Clock evidence `{(capture.get('clock_evidence') or {}).get('source', 'recorded in capture.json')}`. "
            f"Engine mode: **{ict3.get('mode')}**; `entry_authorized` is preserved verbatim.\n")
    else:
        add(f"> Built from the real output of `ict.ict_chart` (revision `{primary.get('source')}`). "
            f"Engine mode: **{ict3.get('mode')}**. `entry_authorized` is preserved verbatim.\n")
    add("## 1. Identification\n")
    add(f"- Instrument: `{primary.get('symbol')}`; frame: `{primary.get('frame')}`; "
        f"time basis: `{'UTC' if verified_utc else primary.get('time_basis')}`; provider: `{provider}`")
    if verified_utc:
        add(f"- `asof`: {primary.get('asof')} UTC = {iso_utc(primary.get('asof'))}")
        add(f"- Last closed bar: {primary.get('latest_closed')} UTC = {iso_utc(primary.get('latest_closed'))}")
        add("- Last close by TF (UTC): " + ", ".join(
            f"{k}={v} ({iso_utc(v)})" for k, v in (primary.get("last_closed_by_tf") or {}).items()))
        add(f"- Capture identity: `{capture.get('capture_id')}`; source revision: "
            f"`{capture.get('source_revision')}`; broker offset applied: `0` s.")
    else:
        add(f"- `asof`: {primary.get('asof')} (MT5 clock) = "
            f"{iso_utc(real_utc(primary.get('asof'), broker_offset))} real UTC")
        add(f"- Last closed bar: {primary.get('latest_closed')} (MT5 clock) = "
            f"{iso_utc(real_utc(primary.get('latest_closed'), broker_offset))} real UTC")
        add(f"- Broker clock offset: `{broker_offset}` s. `asof` and all last-closed epochs below "
            f"are MT5 encoded-clock values; subtract the offset to obtain real UTC.")
        add("- Last close by TF: " + ", ".join(
            f"{k}={v} ({iso_utc(v)} MT5 clock)" for k, v in (primary.get("last_closed_by_tf") or {}).items()))
    add(f"- Bias: **{primary.get('bias')}**; status: **{primary.get('status')}**; "
        f"reason: `{primary.get('context_reason')}`\n")
    add("## 2. Structure / liquidity / POI / events\n")
    add("| TF | Regime (engine) |")
    add("|---|---|")
    for frame in PROFILE:
        add(f"| {frame} | {regime.get(frame, 'not exposed')} |")
    add("")
    add(f"- LTF structure: `{json.dumps(primary.get('structure'), ensure_ascii=False, sort_keys=True)}`")
    add(f"- Retest: `{json.dumps(primary.get('retest'), ensure_ascii=False, sort_keys=True)}`")
    add(f"- Liquidity levels: **{len(liquidity['levels'])}**; POI: **{poi['count']}**; "
        f"ICT events: **{events['count']}**.")
    add(f"- Event states: {', '.join(sorted({e.get('current_state') for e in events['events']})) or 'none'}")
    add(f"- Chart objects: `{json.dumps(chart['counts'], sort_keys=True)}`.")
    add("- No per-zone lifecycle flag is invented; the engine does not expose one. "
        "No full OHLC bars are stored.\n")
    add(f"- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, "
        f"`chart_objects.json`.")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Coverage / freshness derived from engine output
# --------------------------------------------------------------------------
def symbol_freshness(primary, cutoff):
    """M15 freshness only; higher TFs obey their own close calendar (not stale)."""
    last = primary.get("latest_closed")
    if last is None:
        return "UNAVAILABLE"
    diff = int(cutoff) - int(last)
    return "FRESH" if 0 <= diff <= STALE_TOLERANCE_SECONDS else "STALE_FEED"


def tf_freshness(tf, last_closed, cutoff):
    if last_closed is None:
        return "NOT_EXPOSED"
    if tf == "M15":
        diff = int(cutoff) - int(last_closed)
        return "FRESH" if 0 <= diff <= STALE_TOLERANCE_SECONDS else "STALE_FEED"
    return "SCHEDULE_DEPENDENT"


# --------------------------------------------------------------------------
# Validation (everything checked against the generated documents)
# --------------------------------------------------------------------------
def capture_artifact_path(path):
    area, _, rest = path.partition("/")
    symbol, _, name = rest.partition("/")
    return area == "instruments" and bool(symbol) and name in CAPTURE_INSTRUMENT_FILES


def payload_budget_check(sizes):
    """Bound the compact reader payload and the separate capture artifacts."""
    compact_bytes = capture_bytes = 0
    for path, size in sizes:
        if capture_artifact_path(path):
            capture_bytes += size
        else:
            compact_bytes += size
    return {
        "name": "compact_size",
        "passed": compact_bytes < MAX_COMPACT_BUNDLE_BYTES and capture_bytes < MAX_CAPTURE_ARTIFACT_BYTES,
        "detail": (f"compact reader bytes={compact_bytes}, limit (exclusive)={MAX_COMPACT_BUNDLE_BYTES}; "
                   f"capture artifact bytes={capture_bytes}, limit (exclusive)={MAX_CAPTURE_ARTIFACT_BYTES}"),
    }


def compact_size_check(files):
    return payload_budget_check((path, len(artifact_hash_bytes(path, data)))
                                for path, data in files.items() if path != "manifest.json")


def manifest_payload_budget_ok(manifest):
    if manifest.get("schema_version") != SESSION_CAPTURE_SCHEMA_VERSION:
        return True
    entries = manifest.get("files", [])
    if any(type(entry.get("bytes")) is not int or entry["bytes"] <= 0 for entry in entries):
        return False
    return payload_budget_check((entry["path"], entry["bytes"]) for entry in entries)["passed"]


def reading_index(symbols):
    links = " | ".join(f"[{s}](instruments/{safe_symbol(s)}/analysis.md)" for s in sorted(symbols))
    return ("\n## Where to start\n\n"
            "1. Open [validation](validation.json) and check the session date above.\n"
            "2. Read the instrument summaries; open detailed JSON only as needed.\n"
            "3. Use [data quality](data_quality.json) and [manifest](manifest.json) for provenance.\n\n"
            + (links + "\n" if links else ""))


def build_validation(*, london_date, cutoff, expected, symbols, exported, stale, unavailable,
                     files, records, coverage, freshness, session="london_0815",
                     engine_cutoffs_by_symbol=None):
    checks = []

    def check(name, passed, detail=""):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("cutoff_matches_session_date", cutoff == expected,
          f"cutoff={cutoff}, expected({session} {london_date})={expected}")
    check("all_requested_symbols_accounted", len(exported) + len(stale) + len(unavailable) == len(symbols),
          f"requested={len(symbols)} exported={len(exported)} stale={len(stale)} "
          f"unavailable={len(unavailable)}")
    check("no_raw_dump_paths", not any("/raw/" in p or p.endswith(".csv") for p in files),
          "compact bundle must not carry raw OHLC dumps")

    all_auth = [e.get("entry_authorized") for r in records for e in r.get("events", [])]
    check("entry_authorized_preserved_false", all(v is False for v in all_auth),
          f"values={sorted({repr(v) for v in all_auth})}")

    modes = sorted({m for r in records for m in r.get("modes", [])})
    check("mode_observe_only", bool(records) and all(r["modes"] == [EXPECTED_MODE] for r in records)
          and all(e.get("mode") == EXPECTED_MODE for r in records for e in r.get("events", [])),
          f"modes={modes}")
    engine_cutoffs_by_symbol = engine_cutoffs_by_symbol or {}
    check("engine_cutoff_preserved",
          all(type(r["asof"]) is int
              and r["asof"] <= engine_cutoffs_by_symbol.get(r["symbol"], freshness["engine_cutoff"])
              for r in records))

    event_time_keys = ("observed_at", "state_time", "accept_time", "retest_at")
    event_times = [
        (record["symbol"], value) for record in records for event in record["events"]
        for value in ([event.get(key) for key in event_time_keys]
                      + [item.get("at") for item in event.get("transition_history", [])])
        if value is not None
    ]
    check("causal_event_times",
          all(type(value) is int and value <= engine_cutoffs_by_symbol.get(symbol, freshness["engine_cutoff"])
              for symbol, value in event_times))

    poi_docs = [(k.split("/")[1], json.loads(files[k].decode("utf-8")))
                for k in files if k.endswith("/poi.json")]
    lifecycle = [key for _, doc in poi_docs for row in doc.get("pois", [])
                 for key in row if "lifecycle" in str(key).lower()]
    check("no_lifecycle_invented", not lifecycle, f"unexpected lifecycle keys: {sorted(set(lifecycle))}")
    poi_time_keys = ("opened_at", "open", "confirmed_at", "confirmed", "first_touch_at", "touch", "created_at")
    poi_times = [(symbol, row[key]) for symbol, doc in poi_docs for row in doc.get("pois", [])
                 for key in poi_time_keys if row.get(key) is not None]
    check("causal_poi_times",
          all(type(value) is int and value <= engine_cutoffs_by_symbol.get(symbol, freshness["engine_cutoff"])
              for symbol, value in poi_times))

    checks.append(compact_size_check(files))

    check("coverage_hook_present", isinstance(coverage, dict) and "coverage_by_symbol_tf" in coverage,
          "coverage hooks present")
    check("freshness_hook_present", isinstance(freshness, dict) and "freshness_by_symbol_tf" in freshness,
          "freshness hooks present")

    ok = all(c["passed"] for c in checks)
    return {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "snapshot_id": coverage.get("snapshot_id"),
        "cutoff": int(cutoff), "cutoff_utc": iso_utc(cutoff),
        "session": session, "session_date": london_date,
        **({"london_date": london_date} if session.startswith("london_") else {}),
        "checks": checks, "ok": ok,
        "status": "PASS" if ok else "FAIL",
        "scope": "BUNDLE_STRUCTURE",
    }


# --------------------------------------------------------------------------
# Core export: pure function of inputs -> relpath/bytes map
# --------------------------------------------------------------------------
def build_bundle(engine, *, cutoff, london_date=None, out_dir, symbols=None,
                 generated_at=None, source_repository=SOURCE_REPOSITORY, provider=PROVIDER,
                 broker_offset=0, extra_files=None, window=None, settings=None,
                 provider_routes=None, external_results=None):
    cutoff = int(cutoff)
    broker_offset = int(broker_offset or 0)
    engine_cutoff = cutoff + broker_offset    # cutoff in MT5 encoded-clock space
    generated_at = int(generated_at) if generated_at is not None else cutoff
    session = window.name if window else "london_0815"
    session_zone = window.timezone if window else "Europe/London"
    if london_date is None:
        london_date = zoned_iso(cutoff, session_zone)[:10]
    expected = (int(window.cutoff(date_cls.fromisoformat(london_date)).timestamp())
                if window else expected_cutoff(london_date))
    wanted = list(symbols) if symbols else list(engine.MT5_SYMBOLS)
    # de-duplicate deterministically, preserve first-seen order
    seen, ordered = set(), []
    for s in wanted:
        if s not in seen:
            seen.add(s)
            ordered.append(s)
    wanted = ordered
    provider_routes = provider_routes or {}
    external_results = external_results or {}

    try:
        settings = engine.config() if settings is None else settings
    except Exception as exc:
        raise RuntimeError("Cannot load engine settings (no credentials are written): " + sanitize_reason(exc))

    files = dict(extra_files or {})   # e.g. freshness_report.json, hashed with the bundle
    records = []
    capture_metadata_by_symbol = {}
    engine_cutoffs_by_symbol = {}
    coverage_tf = {}
    freshness_tf = {}
    exported, stale, unavailable = [], [], []

    for symbol in wanted:
        route = provider_routes.get(symbol, {})
        source_provider = route.get("provider", provider)
        provided = external_results.get(symbol)
        symbol_offset = int(route.get("clock_offset_seconds", broker_offset))
        typed_external_capture = (isinstance(provided, dict)
                                  and isinstance(provided.get("capture"), dict))
        direct_utc_capture = ((provided is None and source_provider == provider
                               and callable(getattr(engine, "capture_profile", None)))
                              or (typed_external_capture
                                  and provided["capture"].get("time_basis") == "UTC_VERIFIED"))
        if direct_utc_capture:
            # copy_rates_from_pos returns UTC epochs per MetaQuotes' Python API.
            # Do not shift this new capture using the legacy broker-local offset.
            symbol_offset = 0
        symbol_engine_cutoff = cutoff + symbol_offset
        engine_cutoffs_by_symbol[symbol] = symbol_engine_cutoff
        if source_provider != provider and provided is None:
            unavailable.append({
                "symbol": symbol,
                "provider": source_provider,
                "provider_instrument": route.get("provider_instrument"),
                "reason": route.get("reason", "PROVIDER_ADAPTER_NOT_CONFIGURED"),
            })
            continue
        results = {}
        capture = None
        try:
            if provided is not None:
                if typed_external_capture:
                    results, capture = validate_external_capture(
                        symbol, source_provider, route, provided, symbol_engine_cutoff)
                elif not isinstance(provided, dict) or set(provided) != set(PROFILE):
                    raise ValueError("EXTERNAL_PROVIDER_PROFILE_INVALID")
                else:
                    # Compatibility path for existing compact snapshots only;
                    # without OHLC capture it cannot produce ICT-06/07 artifacts.
                    results = {frame: jsonable(provided[frame]) for frame in PROFILE}
            else:
                capture_profile = getattr(engine, "capture_profile", None)
                if callable(capture_profile):
                    from tools.london.chart_renderer import validate_ohlc_capture
                    capture_settings = dict(settings)
                    capture_settings["ict3_application_revision"] = getattr(engine, "APP_REVISION", "unknown")
                    capture = jsonable(capture_profile(capture_settings, symbol, symbol_engine_cutoff))
                    if set(capture.get("analyses", {})) != set(PROFILE) or set(capture.get("candles", {})) != set(PROFILE):
                        raise ValueError("CAPTURE_PROFILE_INVALID")
                    if int(capture.get("engine_cutoff", -1)) != int(symbol_engine_cutoff):
                        raise ValueError("NATIVE_CAPTURE_CUTOFF_MISMATCH")
                    capture["quality"] = validate_ohlc_capture(
                        capture["candles"], symbol_engine_cutoff, capture["analyses"],
                        error_prefix="NATIVE_CAPTURE", exact_timeframe=True)
                    results = capture["analyses"]
                    for tf in PROFILE:
                        rows = capture["candles"][tf]
                        expected_last = results[tf].get("latest_closed")
                        if not rows or int(rows[-1]["closed"]) != int(expected_last):
                            raise ValueError("CAPTURE_ANALYSIS_CANDLE_MISMATCH:" + tf)
                else:
                    for frame in PROFILE:
                        results[frame] = jsonable(engine.ict_chart(settings, symbol, frame, symbol_engine_cutoff))
            primary = results[DEFAULT_FRAME]
            if not primary.get("enabled", True):
                unavailable.append({"symbol": symbol, "reason": primary.get("reason") or "ENGINE_DISABLED"})
                continue
        except Exception as exc:
            unavailable.append({"symbol": symbol, "reason": sanitize_reason(exc)})
            continue

        status = symbol_freshness(primary, symbol_engine_cutoff)
        folder = "instruments/" + safe_symbol(symbol)

        poi = build_poi(symbol, results, primary)
        liquidity = build_liquidity(primary)
        events = build_events(primary)
        chart = build_chart_objects(results, primary)
        analysis = build_analysis(primary, results, cutoff, symbol_offset,
                                  provider=source_provider, capture=capture)

        capture_id = None
        if capture is not None:
            from tools.london.chart_renderer import render_capture
            capture_id = capture["capture_id"]
            capture_metadata_by_symbol[symbol] = {
                "provider": source_provider, "time_basis": capture.get("time_basis"),
                "capture_id": capture_id, "clock_evidence": capture.get("clock_evidence"),
                "provider_instrument": capture.get("provider_instrument", symbol),
            }
            meta = {
                "schema_version": "ict3-ohlc-capture/1.0", "capture_id": capture_id,
                "provider": source_provider,
                "canonical_instrument": capture.get("canonical_instrument", symbol),
                "provider_instrument": capture.get("provider_instrument", route.get("provider_instrument", symbol)),
                "source_revision": capture.get("source_revision", "unknown"),
                "engine_revision": capture.get("engine_revision", capture.get("source_revision", primary.get("source"))),
                "application_revision": capture.get("application_revision", getattr(engine, "APP_REVISION", "unknown")),
                "provider_server": capture.get("provider_server"),
                "cutoff_engine_clock": symbol_engine_cutoff,
                "engine_cutoff_utc": symbol_engine_cutoff if capture.get("time_basis") == "UTC_VERIFIED" else None,
                "time_basis": capture.get("time_basis", "UNKNOWN"),
                "clock_offset_seconds": symbol_offset,
                "offset_applied": False if capture.get("time_basis") == "UTC_VERIFIED" else symbol_offset != 0,
                "real_utc_verified": capture.get("time_basis") == "UTC_VERIFIED",
                "clock_evidence": capture.get("clock_evidence"),
                "digits": capture.get("digits"), "tick_size": capture.get("tick_size"),
                "quality": capture.get("quality", {}),
                "calendar_gap_classification": "PENDING_VERSIONED_PROVIDER_CALENDAR",
                "profile": list(PROFILE), "frames": {},
                "policy": EXPECTED_MODE,
            }
            for tf in PROFILE:
                rows = capture["candles"][tf]
                raw = json_bytes({"capture_id": capture_id, "symbol": symbol, "provider": source_provider,
                                  "timeframe": tf, "time_basis": meta["time_basis"],
                                  "bars": rows})
                digest = hashlib.sha256(raw).hexdigest()
                sidecar = folder + "/ohlc/" + tf + ".json.gz"
                files[sidecar] = gzip.compress(raw, compresslevel=9, mtime=0)
                utc_verified = capture.get("time_basis") == "UTC_VERIFIED"
                meta["frames"][tf] = {"sidecar": sidecar, "sha256_uncompressed": digest,
                                      "bar_count": len(rows),
                                      "first_open": rows[0]["opened"], "last_close": rows[-1]["closed"],
                                      "real_utc_first_open": iso_utc(rows[0]["opened"]) if utc_verified else None,
                                      "real_utc_last_close": iso_utc(rows[-1]["closed"]) if utc_verified else None}
            auxiliary = capture.get("auxiliary_inputs", {})
            auxiliary_bytes = json_bytes({"capture_id": capture_id, "inputs": auxiliary})
            auxiliary_path = folder + "/auxiliary_inputs.json.gz"
            files[auxiliary_path] = gzip.compress(auxiliary_bytes, compresslevel=9, mtime=0)
            meta["auxiliary_inputs"] = {
                "sidecar": auxiliary_path,
                "sha256_uncompressed": hashlib.sha256(auxiliary_bytes).hexdigest(),
                "m15_spread_count": len(auxiliary.get("M15_spread", [])),
            }
            files[folder + "/capture.json"] = json_bytes(meta)
            pngs, render_spec = render_capture(
                capture, symbol=symbol, provider=source_provider, capture_id=capture_id,
                revision=capture.get("engine_revision", getattr(engine, "REVISION", "unknown")),
                cutoff=symbol_engine_cutoff,
                clock_evidence=capture.get("clock_evidence"), objects=chart)
            for tf, png in pngs.items():
                files[folder + "/charts/" + tf + ".png"] = png
            files[folder + "/render_spec.json"] = json_bytes(render_spec)

        files[folder + "/analysis.json"] = json_bytes(analysis)
        files[folder + "/analysis.md"] = (
            md_instrument(symbol, primary, poi, liquidity, events, chart, symbol_offset, session,
                          provider=source_provider, capture=capture)
        ).encode("utf-8")
        files[folder + "/poi.json"] = json_bytes(poi)
        files[folder + "/liquidity.json"] = json_bytes(liquidity)
        files[folder + "/events.json"] = json_bytes(events)
        files[folder + "/chart_objects.json"] = json_bytes(chart)

        last_by_tf = primary.get("last_closed_by_tf", {}) or {}
        coverage_tf[symbol] = {
            tf: {"provider": source_provider,
                 "clock_offset_seconds": symbol_offset,
                 "offset_applied": False if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else symbol_offset != 0,
                 "time_basis": "UTC" if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else "LEGACY_PROVIDER_CLOCK",
                 "engine_cutoff": symbol_engine_cutoff,
                 "engine_cutoff_utc": cutoff,
                 "last_closed": last_by_tf.get(tf),
                 "last_closed_utc": iso_utc(real_utc(last_by_tf.get(tf), symbol_offset)),
                 "last_closed_engine_utc": iso_utc(last_by_tf.get(tf)),
                 "present": tf in last_by_tf and last_by_tf.get(tf) is not None}
            for tf in PROFILE
        }
        freshness_tf[symbol] = {
            tf: {"provider": source_provider,
                 "clock_offset_seconds": symbol_offset,
                 "offset_applied": False if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else symbol_offset != 0,
                 "time_basis": "UTC" if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else "LEGACY_PROVIDER_CLOCK",
                 "engine_cutoff": symbol_engine_cutoff,
                 "engine_cutoff_utc": cutoff,
                 "last_closed": last_by_tf.get(tf),
                 "freshness_status": tf_freshness(tf, last_by_tf.get(tf), symbol_engine_cutoff)}
            for tf in PROFILE
        }

        modes = set()
        if isinstance((primary.get("ict3", {}) or {}).get("mode"), str):
            modes.add(primary["ict3"]["mode"])
        records.append({
            "symbol": symbol, "provider": source_provider, "clock_offset_seconds": symbol_offset,
            "engine_cutoff": symbol_engine_cutoff, "status": status, "asof": primary.get("asof"),
            "asof_real_utc": iso_utc(real_utc(primary.get("asof"), symbol_offset)),
            "latest_closed": primary.get("latest_closed"),
            "latest_closed_real_utc": iso_utc(real_utc(primary.get("latest_closed"), symbol_offset)),
            "last_closed_by_tf": last_by_tf,
            "engine_source": primary.get("source"), "load": (primary.get("ict3", {}) or {}).get("load"),
            "events": events["events"], "modes": sorted(modes), "capture_id": capture_id,
            "time_basis": "UTC" if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else "LEGACY_PROVIDER_CLOCK",
            "offset_applied": False if capture is not None and capture.get("time_basis") == "UTC_VERIFIED" else symbol_offset != 0,
            "clock_evidence": capture.get("clock_evidence") if capture is not None else None,
        })

        if status == "STALE_FEED":
            stale.append({"symbol": symbol, "latest_closed": primary.get("latest_closed"),
                          "latest_closed_utc": iso_utc(primary.get("latest_closed")),
                          "freshness_status": status})
        elif status == "UNAVAILABLE":
            unavailable.append({"symbol": symbol, "reason": "M15_CLOSE_NOT_EXPOSED"})
        else:
            exported.append(symbol)

    exported = sorted(exported)
    stale = sorted(stale, key=lambda x: x["symbol"])
    unavailable = sorted(unavailable, key=lambda x: x["symbol"])

    all_records_utc = bool(records) and all(r["time_basis"] == "UTC" for r in records)
    if all_records_utc:
        engine_cutoff = cutoff
    bundle_clock_offset = 0 if all_records_utc else broker_offset

    coverage = {
        "snapshot_id": None, "coverage_by_symbol_tf": coverage_tf,
        "symbols_expected": len(wanted), "symbols_with_engine_data": len(records),
        "profile": list(PROFILE),
        "hook": "coverage_by_symbol_tf[symbol][tf] = {last_closed, last_closed_utc, present}",
    }
    freshness = {
        "snapshot_id": None, "freshness_by_symbol_tf": freshness_tf,
        "cutoff": cutoff, "engine_cutoff": engine_cutoff,
        "engine_cutoff_utc": cutoff,
        "engine_cutoffs_by_symbol": engine_cutoffs_by_symbol,
        "broker_clock_offset_seconds": bundle_clock_offset,
        "offset_applied": False if all_records_utc else None,
        "time_basis": "UTC" if all_records_utc else "PER_SYMBOL_OR_LEGACY",
        "tolerance_seconds": STALE_TOLERANCE_SECONDS,
        "rule": (("M15 freshness compares UTC closes directly to engine_cutoff_utc; no offset is applied. "
                  "D1/H4/H1 are schedule-dependent against their own close calendar.") if all_records_utc else
                 ("M15 freshness compares the engine latest_closed to the engine cutoff "
                 "(real UTC cutoff + broker clock offset). D1/H4/H1 are "
                 "SCHEDULE_DEPENDENT and are evaluated against their own close calendar.")),
        "hook": "freshness_by_symbol_tf[symbol][tf] = {last_closed, freshness_status}",
    }

    # Deterministic snapshot id from config only (not wall clock).
    config_identity = json.dumps(
        {"cutoff": cutoff, "date": london_date, "symbols": wanted,
         "broker_offset": broker_offset}, sort_keys=True).encode("utf-8")
    snapshot_id = "{}_{}_{}_{}".format(
        session.replace("_", ""), london_date.replace("-", ""), cutoff,
        hashlib.sha256(config_identity).hexdigest()[:10])
    coverage["snapshot_id"] = snapshot_id
    freshness["snapshot_id"] = snapshot_id

    validation = build_validation(
        london_date=london_date, cutoff=cutoff, expected=expected, symbols=wanted,
        exported=exported, stale=stale, unavailable=unavailable, files=files,
        records=records, coverage=coverage, freshness=freshness, session=session,
        engine_cutoffs_by_symbol=engine_cutoffs_by_symbol)

    schema_versions = sorted({str((json.loads(files[k + "/events.json"].decode("utf-8"))).get("schema_version"))
                              for k in ["instruments/" + safe_symbol(s) for s in exported]
                              if k + "/events.json" in files})
    modes_all = sorted({m for r in records for m in r["modes"]})

    # data_quality.json: strictly derived from engine output.
    data_quality = {
        "schema_version": BUNDLE_SCHEMA_VERSION, "snapshot_id": snapshot_id,
        "cutoff": cutoff, "cutoff_utc": iso_utc(cutoff),
        "engine_cutoff_utc": cutoff,
        "broker_clock_offset_seconds": bundle_clock_offset,
        "offset_applied": False if all_records_utc else None,
        "time_basis": "UTC" if all_records_utc else "PER_SYMBOL_OR_LEGACY",
        "engine_cutoff": engine_cutoff,
        "engine_cutoff_clock": "UTC" if all_records_utc else "legacy/provider clock; see per-symbol provenance",
        "bar_count": getattr(engine, "BAR_COUNT", None),
        "profile": list(PROFILE), "stale_tolerance_seconds": STALE_TOLERANCE_SECONDS,
        "per_symbol": {
            r["symbol"]: {
                "provider": r["provider"],
                "clock_offset_seconds": r["clock_offset_seconds"],
                "offset_applied": r["offset_applied"],
                "time_basis": r["time_basis"],
                "capture_id": r.get("capture_id"),
                "clock_evidence": r.get("clock_evidence"),
                "engine_cutoff": r["engine_cutoff"],
                "engine_cutoff_utc": cutoff,
                "status": r["status"], "asof": r["asof"],
                "asof_utc": r.get("asof_real_utc") or iso_utc(r["asof"]),
                "asof_engine_utc": iso_utc(r["asof"]),
                "latest_closed": r["latest_closed"],
                "latest_closed_utc": r.get("latest_closed_real_utc") or iso_utc(r["latest_closed"]),
                "last_closed_by_tf": r["last_closed_by_tf"], "engine_source": r["engine_source"],
                "load": r["load"],
            } for r in sorted(records, key=lambda x: x["symbol"])
        },
        "unavailable": unavailable,
        "note": ("Qualified OHLC arrays are stored only in separate compressed per-timeframe sidecars; "
                 "compact analysis documents contain no raw candle arrays. Unclassified calendar gaps "
                 "remain candidates for versioned provider-calendar review."),
    }
    files["data_quality.json"] = json_bytes(data_quality)
    files["validation.json"] = json_bytes(validation)

    # Annotate each output using the matching capture's clock contract. Existing
    # legacy snapshots retain their provider-offset interpretation.
    for rel, raw in list(files.items()):
        if not rel.endswith(".json"):
            continue
        try:
            doc = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        if isinstance(doc, dict) and "asof" in doc:
            symbol = doc.get("symbol") or doc.get("instrument")
            capture_meta = capture_metadata_by_symbol.get(symbol)
            if capture_meta and capture_meta.get("time_basis") == "UTC_VERIFIED":
                doc.update({
                    "provider": capture_meta["provider"],
                    "provider_instrument": capture_meta["provider_instrument"],
                    "capture_id": capture_meta["capture_id"],
                    "time_basis": "UTC", "broker_clock_offset_seconds": 0,
                    "offset_applied": False,
                    "clock_evidence": capture_meta["clock_evidence"],
                    "asof_real_utc": iso_utc(doc.get("asof")),
                })
            else:
                symbol_offset = int(provider_routes.get(symbol, {}).get(
                    "clock_offset_seconds", broker_offset))
                doc["broker_clock_offset_seconds"] = symbol_offset
                doc["asof_real_utc"] = iso_utc(real_utc(doc.get("asof"), symbol_offset))
            files[rel] = json_bytes(doc)

    def provider_manifest_row(symbol, route):
        row = {"provider": route.get("provider", provider),
               "provider_instrument": route.get("provider_instrument", symbol),
               "clock_offset_seconds": int(route.get("clock_offset_seconds", broker_offset)),
               "engine_cutoff": cutoff + int(route.get("clock_offset_seconds", broker_offset)),
               "status": ("ROUTED" if route.get("provider", provider) == provider
                          else route.get("status", "UNAVAILABLE"))}
        capture_meta = capture_metadata_by_symbol.get(symbol)
        if capture_meta and capture_meta.get("time_basis") == "UTC_VERIFIED":
            row.update({"provider": capture_meta["provider"],
                        "provider_instrument": capture_meta["provider_instrument"],
                        "clock_offset_seconds": 0, "offset_applied": False,
                        "time_basis": "UTC", "engine_cutoff": cutoff,
                        "engine_cutoff_utc": cutoff, "capture_id": capture_meta["capture_id"],
                        "clock_evidence": capture_meta["clock_evidence"],
                        "status": "CAPTURED"})
        return row

    hashed = {p: v for p, v in files.items() if p != "manifest.json"}
    inventory = artifact_inventory(hashed)
    manifest = {
        "schema_version": (SESSION_CAPTURE_SCHEMA_VERSION if "coverage.json" in files
                           else BUNDLE_SCHEMA_VERSION),
        "engine_schema_version": schema_versions,
        "snapshot_id": snapshot_id,
        "session": session,
        "session_date": london_date,
        **({"london_date": london_date} if session.startswith("london_") else {}),
        "snapshot_cutoff_utc": cutoff,
        "snapshot_cutoff_utc_iso": iso_utc(cutoff),
        "snapshot_cutoff_local": zoned_iso(cutoff, session_zone),
        ("snapshot_cutoff_london" if session.startswith("london_") else "snapshot_cutoff_new_york"):
            zoned_iso(cutoff, session_zone),
        "snapshot_cutoff_guayaquil": zoned_iso(cutoff, "America/Guayaquil"),
        "broker_clock_offset_seconds": bundle_clock_offset,
        "offset_applied": False if all_records_utc else None,
        "engine_cutoff_utc": cutoff,
        "engine_cutoff": engine_cutoff,
        "engine_cutoff_clock": ("UTC" if all_records_utc else
                                "provider clock per instrument; consult provider_by_symbol"),
        "generated_at_utc": generated_at,
        "generated_at_utc_iso": iso_utc(generated_at),
        "generated_at_basis": "SOURCE_DATE_EPOCH (defaults to cutoff)" if generated_at == cutoff
                              else "explicit --generated-at / ICT3_GENERATED_AT",
        "expected_cutoff_from_date": expected,
        "cutoff_matches_date": cutoff == expected,
        "engine_revision": str(engine.REVISION),
        "engine_mode": modes_all[0] if len(modes_all) == 1 else modes_all,
        "source_repository": source_repository,
        "provider": (provider if len({row.get("provider", provider)
                                        for row in provider_routes.values()}) <= 1
                      else "MULTI_PROVIDER"),
        "provider_by_symbol": {symbol: provider_manifest_row(symbol, row)
                               for symbol, row in sorted(provider_routes.items())},
        "profile": list(PROFILE),
        "bar_count": getattr(engine, "BAR_COUNT", None),
        "symbols_requested": wanted,
        "symbols_exported": exported,
        "symbols_stale": stale,
        "symbols_unavailable": unavailable,
        "coverage": coverage,
        "freshness": freshness,
        "validation_status": validation["status"],
        "validation_ok": validation["ok"],
        "hash_basis": HASH_BASIS,
        "file_count": len(inventory),
        "total_bytes": sum(entry["bytes"] for entry in inventory),
        "files": inventory,
    }

    clock_summary = (f"UTC epochs for captured sources; no broker offset applied; engine cutoff: `{engine_cutoff}` UTC"
                     if all_records_utc else
                     f"broker/provider clock offset: `{broker_offset}` s; engine cutoff: `{engine_cutoff}` (legacy/provider clock)")
    files["snapshot_global.md"] = (
        f"# ICT 3.0 {session} snapshot\n\n"
        f"- snapshot_id: `{snapshot_id}`\n"
        f"- Session date: `{london_date}`\n"
        f"- cutoff (UTC): `{cutoff}` ({iso_utc(cutoff)})\n"
        f"- cutoff ({session_zone}): `{manifest['snapshot_cutoff_local']}`\n"
        f"- cutoff (America/Guayaquil): `{manifest['snapshot_cutoff_guayaquil']}`\n"
        f"- clock basis: {clock_summary}\n"
        f"- generated_at (UTC): `{generated_at}` ({iso_utc(generated_at)})\n"
        f"- engine revision: `{manifest['engine_revision']}`; mode: `{manifest['engine_mode']}`\n"
        f"- schema: `{manifest['schema_version']}`; engine schema: `{schema_versions}`\n"
        f"- symbols: requested={len(wanted)}, exported={len(exported)}, "
        f"stale={len(stale)}, unavailable={len(unavailable)}\n"
        f"- bundle structure: **{validation['status']}**\n"
        f"- hashes: SHA-256 over LF-normalized text and exact binary bytes; {manifest['file_count']} files, "
        f"{manifest['total_bytes']} bytes (see `manifest.json`).\n\n"
        "Read `manifest.json` for `coverage_by_symbol_tf` and `freshness_by_symbol_tf`; "
        "per-symbol detail is under `instruments/<SYM>/`. `entry_authorized` and `mode` "
        "are engine values copied verbatim. No lifecycle flags are invented.\n"
        + reading_index([r["symbol"] for r in records if r["status"] == "FRESH"])
    ).encode("utf-8")
    # snapshot_global.md is itself part of the hashed set; recompute manifest hashes.
    hashed["snapshot_global.md"] = files["snapshot_global.md"]
    inventory = artifact_inventory(hashed)
    manifest["file_count"] = len(inventory)
    manifest["total_bytes"] = sum(entry["bytes"] for entry in inventory)
    manifest["files"] = inventory

    return {"out_dir": Path(out_dir), "files": files, "manifest": manifest,
            "validation": validation, "snapshot_id": snapshot_id}


def write_bundle(bundle):
    """Materialize the bundle; manifest is written last from exact file bytes."""
    out_dir = bundle["out_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, data in bundle["files"].items():
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    (out_dir / "manifest.json").write_bytes(json_bytes(bundle["manifest"]))
    return out_dir


def export_snapshot(engine, *, cutoff, london_date=None, out_dir, symbols=None,
                    generated_at=None, source_repository=SOURCE_REPOSITORY, provider=PROVIDER,
                    broker_offset=0, extra_files=None, window=None):
    bundle = build_bundle(engine, cutoff=cutoff, london_date=london_date, out_dir=out_dir,
                          symbols=symbols, generated_at=generated_at,
                          source_repository=source_repository, provider=provider,
                          broker_offset=broker_offset, extra_files=extra_files, window=window)
    return write_bundle(bundle), bundle


# --------------------------------------------------------------------------
# Offline self-test with synthetic engine output (monkeypatched ict_chart)
# --------------------------------------------------------------------------
def synthetic_engine():
    """Deterministic stand-in engine; no MT5, no credentials, no real repo."""
    def ict_chart(settings, symbol, frame, cutoff=None):
        cutoff = int(cutoff)
        if symbol == "US30":
            return {"enabled": False, "reason": "ICT automático se aplica al universo confirmado de MT5."}
        last = cutoff if symbol != "USDJPY" else cutoff - 3 * 900
        by_tf = {"D1": (cutoff // 86400) * 86400, "H4": (cutoff // 14400) * 14400,
                 "H1": (cutoff // 3600) * 3600, "M15": last}
        mark_id = f"{frame}-{last}-{symbol}-FVG-1"
        event = {
            "event_id": "evt_" + hashlib.sha256((symbol + str(cutoff)).encode()).hexdigest()[:16],
            "symbol": symbol, "session_open": by_tf["D1"], "observed_at": last,
            "state_time": last, "level_name": "PDH", "level": 1.23450, "direction": 1,
            "current_state": "ACCEPTED_BREAK_WAIT_RETEST", "wait_reason": "RETEST_NOT_OBSERVED",
            "pending_evidence": ["RETEST_NOT_OBSERVED"], "entry_authorized": False,
            "mode": EXPECTED_MODE,
        }
        return {
            "enabled": True, "source": "synthetic-revision", "symbol": symbol, "frame": frame,
            "time_basis": "Reloj MT5 (synthetic)", "asof": cutoff, "latest_closed": last,
            "bias": "BULLISH" if symbol == "EURUSD" else "BEARISH", "status": "OBSERVE",
            "context_reason": "SYNTHETIC", "regime": {"D1": "BULL", "H4": "BULL", "H1": "RANGE", "M15": "BULL"},
            "structure": {"BOS": True}, "retest": {"state": "NONE"},
            "last_closed_by_tf": by_tf,
            "marks": [{"id": mark_id, "tf": frame, "kind": "FVG", "direction": 1,
                       "low": 1.23400, "high": 1.23500, "open": last - 900,
                       "confirmed": last, "touch": None, "related": False}],
            "pois": [],
            "daily_liquidity": {"pdh": 1.23500, "pdl": 1.23000, "source_open": by_tf["D1"],
                                "session_open": by_tf["D1"], "events": []},
            "ict3_breaks": [],
            "ict3": {"schema_version": "0.2-research", "mode": EXPECTED_MODE, "events": [event],
                     "load": {"load_reason": "NOT_REQUESTED_NO_M15_RETEST",
                              "coverage": {"m5_bars_closed": 0, "m1_bars_closed": 0}}},
            "book22": [], "friday_reference": None,
        }

    return SimpleNamespace(
        ict_chart=ict_chart, REVISION="synthetic-revision", PROFILE=PROFILE, BAR_COUNT=550,
        MT5_SYMBOLS=("EURUSD", "GBPJPY", "USDJPY", "US30"),
        CATALOG={"forex": ["EURUSD", "GBPJPY", "USDJPY"], "indices": {"US30": "US30"}},
        config=lambda: {"offline": True}, module=None,
    )


def self_test(verbose=True):
    import tempfile
    cutoff = expected_cutoff("2026-11-23")
    engine = synthetic_engine()
    # Keep all transient writes beside this module (isolated workspace).
    tmp_root = str(Path(__file__).resolve().parent)
    with tempfile.TemporaryDirectory(prefix="ict3_london_selftest_", dir=tmp_root) as tmp:
        a, b = Path(tmp) / "a", Path(tmp) / "b"
        _, bundle_a = export_snapshot(engine, cutoff=cutoff, london_date="2026-11-23", out_dir=a)
        _, bundle_b = export_snapshot(engine, cutoff=cutoff, london_date="2026-11-23", out_dir=b)
        names_a = sorted(str(p.relative_to(a)).replace("\\", "/") for p in a.rglob("*") if p.is_file())
        names_b = sorted(str(p.relative_to(b)).replace("\\", "/") for p in b.rglob("*") if p.is_file())
        assert names_a == names_b, "different file sets"
        for rel in names_a:
            da, db = (a / rel).read_bytes(), (b / rel).read_bytes()
            assert da == db, f"non-idempotent file: {rel}"
        m = bundle_a["manifest"]
        assert m["validation_ok"] is True
        assert m["snapshot_cutoff_london"].startswith("2026-11-23T08:15:00")
        assert m["snapshot_cutoff_guayaquil"].startswith("2026-11-23T03:15:00")
        assert m["engine_mode"] == EXPECTED_MODE
        assert [s["symbol"] for s in m["symbols_stale"]] == ["USDJPY"]
        assert [s["symbol"] for s in m["symbols_unavailable"]] == ["US30"]
        assert set(m["symbols_exported"]) == {"EURUSD", "GBPJPY"}
        if verbose:
            print(f"SELF-TEST PASS: {len(names_a)} files byte-identical across two runs; "
                  f"snapshot_id={m['snapshot_id']}")
    return True


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=os.environ.get("ICT3_ROOT"),
                        help="ICT 3.0 project root (env ICT3_ROOT allowed)")
    parser.add_argument("--cutoff", type=int, default=None, help="causal cutoff, UTC epoch seconds")
    parser.add_argument("--date", dest="london_date", default=None, help="London date YYYY-MM-DD")
    parser.add_argument("--out", default=None, help="snapshot output folder")
    parser.add_argument("--symbols", nargs="*", default=None, help="optional catalog symbols")
    parser.add_argument("--broker-offset-seconds", type=int,
                        default=int(os.environ.get("ICT3_BROKER_OFFSET", "0")),
                        help="MT5 encoded-clock offset versus real UTC, measured at capture time")
    parser.add_argument("--generated-at", type=int,
                        default=(int(os.environ["ICT3_GENERATED_AT"])
                                 if os.environ.get("ICT3_GENERATED_AT") else None),
                        help="override generated_at_utc (defaults to cutoff for reproducibility)")
    parser.add_argument("--self-test", action="store_true", help="offline synthetic self-test")
    args = parser.parse_args(argv)

    if args.symbols:
        flat = []
        for token in args.symbols:
            flat.extend(p.strip() for p in token.split(",") if p.strip())
        args.symbols = flat

    if args.self_test:
        ok = self_test(verbose=True)
        return 0 if ok else 1

    if not args.root:
        parser.error("--root or ICT3_ROOT is required")
    if not args.out:
        parser.error("--out is required")
    if args.cutoff is None and not args.london_date:
        parser.error("provide --cutoff or --date")
    cutoff = args.cutoff if args.cutoff is not None else expected_cutoff(args.london_date)

    engine = load_engine(args.root)
    out_dir, bundle = export_snapshot(
        engine, cutoff=cutoff, london_date=args.london_date, out_dir=args.out,
        symbols=args.symbols, generated_at=args.generated_at,
        broker_offset=args.broker_offset_seconds)
    m = bundle["manifest"]
    print("WROTE", out_dir, flush=True)
    print("BROKER_OFFSET", args.broker_offset_seconds, "engine_cutoff", m["engine_cutoff"], flush=True)
    print("SNAPSHOT", m["snapshot_id"], "cutoff", m["snapshot_cutoff_utc_iso"],
          "london", m["snapshot_cutoff_london"], "guayaquil", m["snapshot_cutoff_guayaquil"], flush=True)
    print("COUNTS", "exported", len(m["symbols_exported"]), "stale", len(m["symbols_stale"]),
          "unavailable", len(m["symbols_unavailable"]), "files", m["file_count"],
          "bytes", m["total_bytes"], "validation", m["validation_status"], flush=True)
    print("NOTE", "Local structural validation completed; publication requires canonical certification.",
          flush=True)
    return 0 if bundle["validation"]["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
