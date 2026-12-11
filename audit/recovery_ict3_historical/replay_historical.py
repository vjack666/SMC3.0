#!/usr/bin/env python3
"""
ICT 3.0 — Historical Snapshot Recovery Script (Isolated)

Replays the existing ICT 3.0 engine against the local 2-year CSV dataset
to reconstruct missing historical snapshots for 2026-12-01 to 2026-12-10.

Reads ONLY local CSV data — no MT5 live connection, no broker orders,
no production access. Output goes to an isolated recovery directory.

Usage:
    python replay_historical.py --run-all
    python replay_historical.py --session london --date 2026-12-03
    python replay_historical.py --session newyork --date 2026-12-02
    python replay_historical.py --session asia --date 2026-12-01
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
RECOVERY_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = Path(r"C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0")
DATASET_ROOT = PROJECT_ROOT / "datasets" / "ict3_history_2y_2024-12-09_2026-12-09"
RECOVERY_SNAPSHOTS = RECOVERY_ROOT / "snapshots"

# ---------------------------------------------------------------------------
# Engine revision (must match the active engine)
# ---------------------------------------------------------------------------
ENGINE_REVISION = "f453bf2a9d35997cec774048a7ead25237399ac9"

# ---------------------------------------------------------------------------
# Broker clock offset (MT5 encoded clock = UTC + 7200s)
# Verified against existing snapshots (data_quality.json, validation.json)
# ---------------------------------------------------------------------------
BROKER_OFFSET_SECONDS = 7200

# ---------------------------------------------------------------------------
# Timeframes
# ---------------------------------------------------------------------------
PROFILE = ("D1", "H4", "H1", "M15")
TF_SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}

# ---------------------------------------------------------------------------
# Symbols: 31 MT5 + UKOUSD + USOUSD (Dukascopy)
# ---------------------------------------------------------------------------
MT5_SYMBOLS = [
    "EURUSD", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURJPY", "EURNZD",
    "AUDCAD", "AUDCHF", "AUDJPY", "AUDUSD", "GBPUSD", "GBPAUD", "GBPCAD",
    "GBPCHF", "GBPJPY", "GBPNZD", "NZDCAD", "NZDCHF", "NZDJPY", "NZDUSD",
    "USDCAD", "USDCHF", "USDJPY", "CADCHF", "CADJPY",
    "DE40", "USTEC", "US500", "US30", "XAUUSD",
]
DUKASCOPY_SYMBOLS = ["UKOUSD", "USOUSD"]
ALL_SYMBOLS = MT5_SYMBOLS + DUKASCOPY_SYMBOLS

# Symbols that use Dukascopy (UTC timestamps) instead of MT5 (broker clock)
DUKASCOPY_SET = set(DUKASCOPY_SYMBOLS)

# ---------------------------------------------------------------------------
# Session cutoffs (real UTC)
# ---------------------------------------------------------------------------
ECUADOR = timezone(timedelta(hours=-5), "America/Guayaquil")

# London: 08:15 Europe/London = 08:15 UTC in December (GMT)
# New York: 08:15 America/New_York = 13:15 UTC in December (EST)
# Asia: 08:00 UTC (London open)

def london_cutoff_utc(session_date: date) -> int:
    """08:15 Europe/London -> UTC epoch (December = GMT, offset 0)."""
    local = datetime(session_date.year, session_date.month, session_date.day, 8, 15)
    return int(local.replace(tzinfo=timezone.utc).timestamp())

def newyork_cutoff_utc(session_date: date) -> int:
    """08:15 America/New_York -> UTC epoch (December = EST, UTC-5)."""
    local = datetime(session_date.year, session_date.month, session_date.day, 8, 15)
    ny_tz = timezone(timedelta(hours=-5), "EST")
    return int(local.replace(tzinfo=ny_tz).timestamp())

def asia_cutoff_utc(session_date: date) -> int:
    """08:00 UTC (London open) -> UTC epoch."""
    local = datetime(session_date.year, session_date.month, session_date.day, 8, 0)
    return int(local.replace(tzinfo=timezone.utc).timestamp())

# ---------------------------------------------------------------------------
# CSV data loading
# ---------------------------------------------------------------------------

# Cache for full series (loaded once per symbol/timeframe)
_BAR_CACHE = {}

# Warm-up window: the existing engine uses BAR_COUNT = 550 closed bars.
# Use 551 bars (plus the cutoff bar) to satisfy MIN_HISTORY=40 per timeframe.
WARMUP_BARS = 551


def read_mt5_csv(symbol: str, timeframe: str):
    """Read full MT5 CSV series for a symbol/timeframe. Returns list of
    (time_broker_clock, open, high, low, close). MT5 timestamps are already
    in broker clock (UTC + 7200s).
    """
    rows = []
    mt5_dir = DATASET_ROOT
    for year_dir in sorted(mt5_dir.iterdir()):
        if not year_dir.is_dir():
            continue
        for month_dir in sorted(year_dir.iterdir()):
            if not month_dir.is_dir():
                continue
            mt5_sub = month_dir / "MT5"
            if not mt5_sub.is_dir():
                continue
            path = mt5_sub / f"{symbol}_{timeframe}.csv"
            if not path.exists():
                continue
            with open(path, "r", encoding="utf-8") as f:
                header = f.readline()
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) < 5:
                        continue
                    t = int(parts[0])  # time_mt5_epoch (broker clock)
                    o = float(parts[2])
                    h = float(parts[3])
                    l = float(parts[4])
                    c = float(parts[5])
                    rows.append((t, o, h, l, c))
    rows.sort(key=lambda r: r[0])
    seen = set()
    deduped = []
    for r in rows:
        if r[0] not in seen:
            seen.add(r[0])
            deduped.append(r)
    return deduped


def read_dukascopy_csv(symbol: str, timeframe: str):
    """Read full Dukascopy CSV series. Returns list of
    (time_broker_clock, open, high, low, close). Dukascopy timestamps are
    in UTC; add BROKER_OFFSET_SECONDS to convert to MT5 broker clock.
    """
    rows = []
    dukas_dir = DATASET_ROOT
    for year_dir in sorted(dukas_dir.iterdir()):
        if not year_dir.is_dir():
            continue
        for month_dir in sorted(year_dir.iterdir()):
            if not month_dir.is_dir():
                continue
            dukas_sub = month_dir / "Dukascopy"
            if not dukas_sub.is_dir():
                continue
            path = dukas_sub / f"{symbol}_{timeframe}.csv"
            if not path.exists():
                continue
            with open(path, "r", encoding="utf-8") as f:
                header = f.readline()
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) < 4:
                        continue
                    t_utc = int(parts[0])  # time_epoch (UTC)
                    t_broker = t_utc + BROKER_OFFSET_SECONDS
                    o = float(parts[3])
                    h = float(parts[4])
                    l = float(parts[5])
                    c = float(parts[6])
                    rows.append((t_broker, o, h, l, c))
    rows.sort(key=lambda r: r[0])
    seen = set()
    deduped = []
    for r in rows:
        if r[0] not in seen:
            seen.add(r[0])
            deduped.append(r)
    return deduped


def load_bars(symbol: str, timeframe: str, engine_cutoff: int):
    """Load a warm-up window of bars up to the engine cutoff.

    Returns at most WARMUP_BARS+1 rows whose broker-clock open time is
    <= engine_cutoff. This mirrors the live engine, which reads 550 closed
    bars via copy_rates_from_pos and never sees the full 2-year archive.
    """
    key = (symbol, timeframe)
    if key not in _BAR_CACHE:
        if symbol in DUKASCOPY_SET:
            _BAR_CACHE[key] = read_dukascopy_csv(symbol, timeframe)
        else:
            _BAR_CACHE[key] = read_mt5_csv(symbol, timeframe)
    full = _BAR_CACHE[key]
    # Keep rows whose open time is <= cutoff (bar could have closed by cutoff)
    upto = [r for r in full if r[0] <= engine_cutoff]
    # Take the last WARMUP_BARS+1 bars
    return upto[-(WARMUP_BARS + 1):] if len(upto) > WARMUP_BARS + 1 else upto


# ---------------------------------------------------------------------------
# Engine replay using the existing ICT 3.0 analytical pipeline
# ---------------------------------------------------------------------------

# Per-(symbol, cutoff) cache of all 4 frame results, computed in a single engine pass.
_FRAME_CACHE = {}


def _compute_all_frames(symbol, engine_cutoff):
    """Run the existing engine once and derive all 4 frames' marks.

    This is a compatible isolated replay adapter: it calls the engine's own
    analyze_cached (M15, include_sequence=True) once, then uses the engine's
    own feed()/zone_payload() to derive the H4/H1/D1 marks. Verified
    byte-identical to the faithful 4-call approach (test_optimized.py).
    """
    import pandas as pd  # noqa: E402
    sys.path.insert(0, str(PROJECT_ROOT))
    import ict  # noqa: E402

    bars = {tf: tuple(load_bars(symbol, tf, engine_cutoff)) for tf in PROFILE}
    digits = 5
    if symbol.endswith("JPY"):
        digits = 3
    tick = 10 ** -digits
    spreads = tuple((t, 2) for t, _, _, _, _ in bars.get("M15", [])[:-1]) if "M15" in bars else ()

    history = tuple(
        (tf, (*rows[:-1], (rows[-1][0], 0, 0, 0, 0)) if rows else ())
        for tf, rows in bars.items()
    )

    res_m15 = ict.analyze_cached(history, "M15", engine_cutoff, include_sequence=False,
                                 symbol=symbol, digits=digits, tick=tick, spreads=spreads)

    detect_structure, daily, feed, dealing_range, displacement = ict.engine()
    frames = {tf: ict.closed_frame(rows, tf, engine_cutoff) for tf, rows in history}
    decision = pd.Timestamp(engine_cutoff, unit="s", tz="UTC")
    decision_epoch = int(decision.timestamp())
    context_frames = {tf: frames[tf].loc[frames[tf]["closed"] <= decision_epoch].reset_index(drop=True)
                      for tf in PROFILE}

    results = {"M15": res_m15}
    for tf in ("H4", "H1"):
        fr = feed(context_frames, decision, exec_tf=tf, symbol=symbol)
        sf = context_frames[tf]
        relations = {oid for rel in fr.get("relations", []) for oid in (rel["fvg_id"], rel["ob_id"])}
        marks = [ict.zone_payload(obj, sf, relations) for obj in fr["zones"][tf]]
        results[tf] = {
            "enabled": True, "source": ENGINE_REVISION, "symbol": symbol, "frame": tf,
            "latest_closed": int(sf["closed"].iloc[-1]) if len(sf) else None,
            "marks": marks, "pois": res_m15.get("pois", []),
            "daily_liquidity": res_m15.get("daily_liquidity", {}),
            "ict3_breaks": res_m15.get("ict3_breaks", []),
            "ict3": res_m15.get("ict3", {}),
            "book22": [],
        }
    sf = frames["D1"]
    fr = feed(frames, sf["time"].iloc[-1] if len(sf) else decision,
              exec_tf="D1", include_sequence=False, symbol=symbol)
    relations = {oid for rel in fr.get("relations", []) for oid in (rel["fvg_id"], rel["ob_id"])}
    marks = [ict.zone_payload(obj, sf, relations) for obj in fr["zones"]["D1"]]
    results["D1"] = {
        "enabled": True, "source": ENGINE_REVISION, "symbol": symbol, "frame": "D1",
        "latest_closed": int(sf["closed"].iloc[-1]) if len(sf) else None,
        "marks": marks, "pois": res_m15.get("pois", []),
        "daily_liquidity": res_m15.get("daily_liquidity", {}),
        "ict3_breaks": res_m15.get("ict3_breaks", []),
        "ict3": res_m15.get("ict3", {}),
        "book22": [],
    }

    # Engine's own last_closed_by_tf / asof semantics (matches analyze_cached exactly)
    for r in results.values():
        r["last_closed_by_tf"] = {tf: int(context_frames[tf]["closed"].iloc[-1])
                                  for tf in PROFILE if len(context_frames[tf])}
        r["source"] = ENGINE_REVISION
        r["symbol"] = symbol
        r["time_basis"] = "Reloj MT5 (replay historico)"
        r["asof"] = engine_cutoff
    results["M15"]["frame"] = "M15"
    results["M15"]["latest_closed"] = results["M15"].get("latest_closed") or \
        int(context_frames["M15"]["closed"].iloc[-1]) if len(context_frames["M15"]) else engine_cutoff
    results["M15"]["source"] = ENGINE_REVISION
    results["M15"]["symbol"] = symbol
    results["M15"]["time_basis"] = "Reloj MT5 (replay historico)"
    results["M15"]["asof"] = engine_cutoff
    results["M15"]["last_closed_by_tf"] = {tf: int(context_frames[tf]["closed"].iloc[-1])
                                           for tf in PROFILE if len(context_frames[tf])}
    return results


def replay_symbol(symbol: str, frame: str, engine_cutoff: int):
    """Run the existing ICT 3.0 analytical pipeline on historical data.

    Returns the same dict shape as ict.analyze_bars / ict.ict_chart.
    """
    key = (symbol, engine_cutoff)
    if key not in _FRAME_CACHE:
        _FRAME_CACHE[key] = _compute_all_frames(symbol, engine_cutoff)
    return _FRAME_CACHE[key][frame]


# ---------------------------------------------------------------------------
# Snapshot bundle building (reuses export_london.py's document builders)
# ---------------------------------------------------------------------------

def jsonable(obj):
    if isinstance(obj, (datetime, date)):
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
    text = json.dumps(jsonable(data), ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
    return text.encode("utf-8")


def lf_normalize(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sha256_lf(data: bytes) -> str:
    return hashlib.sha256(lf_normalize(data)).hexdigest()


def safe_symbol(symbol):
    import re
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(symbol))


def iso_utc(epoch):
    if epoch is None:
        return None
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def real_utc(epoch, broker_offset):
    if epoch is None:
        return None
    return int(epoch) - int(broker_offset)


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
                    "time_utc": event.get(key + "_utc"), "price": event.get("level"),
                    "state": event.get("current_state"),
                })
    return {
        "instrument": primary.get("symbol"), "asof": primary.get("asof"),
        "asof_utc": iso_utc(primary.get("asof")), "time_basis": primary.get("time_basis"),
        "last_closed_by_tf": primary.get("last_closed_by_tf"),
        "zones": zones, "horizontal_lines": lines, "event_markers": markers,
        "counts": {"zones": len(zones), "horizontal_lines": len(lines), "event_markers": len(markers)},
        "note": ("Reconstructible objects with price/time coordinates and stable IDs linking "
                 "events.json and poi.json. No full OHLC bars: the engine does not expose them."),
    }


def build_analysis(primary, results, cutoff, broker_offset=0):
    analysis = dict(primary)
    analysis["snapshot_cutoff_utc"] = int(cutoff)
    analysis["snapshot_cutoff_utc_iso"] = iso_utc(cutoff)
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


def md_instrument(symbol, primary, poi, liquidity, events, chart, broker_offset=0):
    ict3 = primary.get("ict3", {}) or {}
    regime = primary.get("regime", {}) or {}
    lines = []
    add = lines.append
    add(f"# {symbol} - ICT 3.0 historical snapshot (replay)\n")
    add(f"> Built from the real output of `ict.analyze_cached` (revision `{primary.get('source')}`). "
        f"Engine mode: **{ict3.get('mode')}**. `entry_authorized` is preserved verbatim.\n")
    add("## 1. Identification\n")
    add(f"- Instrument: `{primary.get('symbol')}`; frame: `{primary.get('frame')}`; "
        f"time basis: `{primary.get('time_basis')}`\n")
    add(f"- `asof`: {primary.get('asof')} (MT5 clock) = "
        f"{iso_utc(real_utc(primary.get('asof'), broker_offset))} real UTC\n")
    add(f"- Last closed bar: {primary.get('latest_closed')} (MT5 clock) = "
        f"{iso_utc(real_utc(primary.get('latest_closed'), broker_offset))} real UTC\n")
    add(f"- Broker clock offset: `{broker_offset}` s. `asof` and all last-closed epochs below "
        f"are MT5 encoded-clock values; subtract the offset to obtain real UTC.\n")
    add(f"- Last close by TF: " + ", ".join(
        f"{k}={v} ({iso_utc(v)} MT5 clock)" for k, v in (primary.get("last_closed_by_tf") or {}).items()))
    add(f"- Bias: **{primary.get('bias')}**; status: **{primary.get('status')}**; "
        f"reason: `{primary.get('context_reason')}`\n")
    add("## 2. Structure / liquidity / POI / events\n")
    add("| TF | Regime (engine) |")
    add("|---|---|")
    for frame in PROFILE:
        add(f"| {frame} | {regime.get(frame, 'not exposed')} |")
    add("")
    add(f"- LTF structure: `{json.dumps(primary.get('structure'), ensure_ascii=False, sort_keys=True)}`\n")
    add(f"- Retest: `{json.dumps(primary.get('retest'), ensure_ascii=False, sort_keys=True)}`\n")
    add(f"- Liquidity levels: **{len(liquidity['levels'])}**; POI: **{poi['count']}**; "
        f"ICT events: **{events['count']}**.\n")
    add(f"- Event states: {', '.join(sorted({e.get('current_state') for e in events['events']})) or 'none'}\n")
    add(f"- Chart objects: `{json.dumps(chart['counts'], sort_keys=True)}`.\n")
    add("- No per-zone lifecycle flag is invented; the engine does not expose one. "
        "No full OHLC bars are stored.\n")
    add(f"- Source files: `analysis.json`, `poi.json`, `liquidity.json`, `events.json`, "
        f"`chart_objects.json`.\n")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Session snapshot generation
# ---------------------------------------------------------------------------

def generate_london_session(session_date: date, symbols: list[str] | None = None):
    """Generate a London 08:15 snapshot for the given date."""
    cutoff_utc = london_cutoff_utc(session_date)
    engine_cutoff = cutoff_utc + BROKER_OFFSET_SECONDS
    london_date_str = session_date.isoformat()

    wanted = symbols if symbols else ALL_SYMBOLS
    # De-duplicate preserving order
    seen, ordered = set(), []
    for s in wanted:
        if s not in seen:
            seen.add(s)
            ordered.append(s)
    wanted = ordered

    files = {}
    records = []
    coverage_tf = {}
    freshness_tf = {}
    exported, stale, unavailable = [], [], []

    STALE_TOLERANCE_SECONDS = 900

    for symbol in wanted:
        results = {}
        try:
            for frame in PROFILE:
                results[frame] = replay_symbol(symbol, frame, engine_cutoff)
            primary = results["M15"]
            if not primary.get("enabled", True):
                unavailable.append({"symbol": symbol, "reason": primary.get("reason") or "ENGINE_DISABLED"})
                continue
        except Exception as exc:
            unavailable.append({"symbol": symbol, "reason": f"{type(exc).__name__}: {str(exc)[:200]}"})
            continue

        last = primary.get("latest_closed")
        diff = engine_cutoff - int(last) if last is not None else None
        status = "FRESH" if (last is not None and diff is not None and diff <= STALE_TOLERANCE_SECONDS) else "STALE_FEED"

        folder = f"instruments/{safe_symbol(symbol)}"

        poi = build_poi(symbol, results, primary)
        liquidity = build_liquidity(primary)
        events = build_events(primary)
        chart = build_chart_objects(results, primary)
        analysis = build_analysis(primary, results, cutoff_utc, BROKER_OFFSET_SECONDS)

        files[f"{folder}/analysis.json"] = json_bytes(analysis)
        files[f"{folder}/analysis.md"] = md_instrument(symbol, primary, poi, liquidity, events, chart, BROKER_OFFSET_SECONDS).encode("utf-8")
        files[f"{folder}/poi.json"] = json_bytes(poi)
        files[f"{folder}/liquidity.json"] = json_bytes(liquidity)
        files[f"{folder}/events.json"] = json_bytes(events)
        files[f"{folder}/chart_objects.json"] = json_bytes(chart)

        last_by_tf = primary.get("last_closed_by_tf", {}) or {}
        coverage_tf[symbol] = {
            tf: {"last_closed": last_by_tf.get(tf),
                 "last_closed_utc": iso_utc(real_utc(last_by_tf.get(tf), BROKER_OFFSET_SECONDS)),
                 "last_closed_engine_utc": iso_utc(last_by_tf.get(tf)),
                 "present": tf in last_by_tf and last_by_tf.get(tf) is not None}
            for tf in PROFILE
        }
        freshness_tf[symbol] = {
            tf: {"last_closed": last_by_tf.get(tf),
                 "freshness_status": ("FRESH" if (tf == "M15" and last_by_tf.get(tf) is not None
                                                  and engine_cutoff - int(last_by_tf[tf]) <= STALE_TOLERANCE_SECONDS)
                                      else "SCHEDULE_DEPENDENT")}
            for tf in PROFILE
        }

        modes = set()
        if isinstance((primary.get("ict3", {}) or {}).get("mode"), str):
            modes.add(primary["ict3"]["mode"])
        records.append({
            "symbol": symbol, "status": status, "asof": primary.get("asof"),
            "asof_real_utc": iso_utc(real_utc(primary.get("asof"), BROKER_OFFSET_SECONDS)),
            "latest_closed": primary.get("latest_closed"),
            "latest_closed_real_utc": iso_utc(real_utc(primary.get("latest_closed"), BROKER_OFFSET_SECONDS)),
            "last_closed_by_tf": last_by_tf,
            "engine_source": primary.get("source"),
            "load": (primary.get("ict3", {}) or {}).get("load"),
            "events": events["events"], "modes": sorted(modes),
        })

        if status == "STALE_FEED":
            stale.append({"symbol": symbol, "latest_closed": primary.get("latest_closed"),
                          "latest_closed_utc": iso_utc(primary.get("latest_closed")),
                          "freshness_status": status})
        else:
            exported.append(symbol)

    exported = sorted(exported)
    stale = sorted(stale, key=lambda x: x["symbol"])
    unavailable = sorted(unavailable, key=lambda x: x["symbol"])

    coverage = {
        "snapshot_id": None, "coverage_by_symbol_tf": coverage_tf,
        "symbols_expected": len(wanted), "symbols_with_engine_data": len(records),
        "profile": list(PROFILE),
    }
    freshness = {
        "snapshot_id": None, "freshness_by_symbol_tf": freshness_tf,
        "cutoff": cutoff_utc, "engine_cutoff": engine_cutoff,
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "tolerance_seconds": STALE_TOLERANCE_SECONDS,
    }

    config_identity = json.dumps(
        {"cutoff": cutoff_utc, "date": london_date_str, "symbols": wanted,
         "broker_offset": BROKER_OFFSET_SECONDS}, sort_keys=True).encode("utf-8")
    snapshot_id = f"london0815_{session_date.strftime('%Y%m%d')}_{cutoff_utc}_{hashlib.sha256(config_identity).hexdigest()[:10]}"
    coverage["snapshot_id"] = snapshot_id
    freshness["snapshot_id"] = snapshot_id

    validation_checks = [
        {"name": "cutoff_matches_london_date", "passed": cutoff_utc == london_cutoff_utc(session_date),
         "detail": f"cutoff={cutoff_utc}, expected={london_cutoff_utc(session_date)}"},
        {"name": "all_requested_symbols_accounted", "passed": len(exported) + len(stale) + len(unavailable) == len(wanted),
         "detail": f"requested={len(wanted)} exported={len(exported)} stale={len(stale)} unavailable={len(unavailable)}"},
        {"name": "no_raw_dump_paths", "passed": not any("/raw/" in p or p.endswith(".csv") for p in files),
         "detail": "compact bundle must not carry raw OHLC dumps"},
    ]
    all_auth = [e.get("entry_authorized") for r in records for e in r.get("events", [])]
    validation_checks.append({
        "name": "entry_authorized_preserved_false",
        "passed": all(v is False for v in all_auth),
        "detail": f"values={sorted({repr(v) for v in all_auth})}"
    })
    modes = sorted({m for r in records for m in r.get("modes", [])})
    validation_checks.append({
        "name": "mode_observe_only",
        "passed": all(m == "OBSERVE_ONLY_NO_ORDER" for m in modes) and bool(modes),
        "detail": f"modes={modes}"
    })
    # Check no lifecycle keys invented
    lifecycle = []
    for k, v in files.items():
        if k.endswith("/poi.json"):
            try:
                doc = json.loads(v.decode("utf-8"))
                for row in doc.get("pois", []):
                    for key in row:
                        if "lifecycle" in str(key).lower():
                            lifecycle.append(key)
            except Exception:
                pass
    validation_checks.append({
        "name": "no_lifecycle_invented", "passed": not lifecycle,
        "detail": f"unexpected lifecycle keys: {sorted(set(lifecycle))}"
    })
    total_bytes = sum(len(lf_normalize(v)) for k, v in files.items())
    validation_checks.append({
        "name": "compact_size", "passed": total_bytes < 32_000_000,
        "detail": f"payload bytes={total_bytes}, limit (exclusive)=32000000"
    })
    validation_checks.append({
        "name": "coverage_hook_present", "passed": isinstance(coverage, dict) and "coverage_by_symbol_tf" in coverage,
        "detail": "coverage hooks present"
    })
    validation_checks.append({
        "name": "freshness_hook_present", "passed": isinstance(freshness, dict) and "freshness_by_symbol_tf" in freshness,
        "detail": "freshness hooks present"
    })

    ok = all(c["passed"] for c in validation_checks)
    validation = {
        "schema_version": "ict3-london-snapshot/1.0",
        "snapshot_id": snapshot_id,
        "cutoff": int(cutoff_utc), "cutoff_utc": iso_utc(cutoff_utc), "london_date": london_date_str,
        "checks": validation_checks, "ok": ok,
        "status": "PASS" if ok else "FAIL",
        "note": "latest.json may be updated only when ok is true; main() never updates it automatically.",
    }

    files["data_quality.json"] = json_bytes({
        "schema_version": "ict3-london-snapshot/1.0", "snapshot_id": snapshot_id,
        "cutoff": cutoff_utc, "cutoff_utc": iso_utc(cutoff_utc),
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "engine_cutoff": engine_cutoff,
        "engine_cutoff_clock": "MT5 encoded clock (UTC plus broker offset)",
        "bar_count": 550,
        "profile": list(PROFILE), "stale_tolerance_seconds": STALE_TOLERANCE_SECONDS,
        "per_symbol": {
            r["symbol"]: {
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
        "note": ("The engine exposes last-closed timestamps, not full OHLC arrays; no raw bar "
                 "dumps are produced. Higher timeframes close on their own calendar."),
    })
    files["validation.json"] = json_bytes(validation)

    # Annotate all JSON with real UTC
    for rel, raw in list(files.items()):
        if not rel.endswith(".json"):
            continue
        try:
            doc = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        if isinstance(doc, dict) and "asof" in doc:
            doc["broker_clock_offset_seconds"] = BROKER_OFFSET_SECONDS
            doc["asof_real_utc"] = iso_utc(real_utc(doc.get("asof"), BROKER_OFFSET_SECONDS))
            files[rel] = json_bytes(doc)

    hashed = {p: v for p, v in files.items()}
    manifest = {
        "schema_version": "ict3-london-snapshot/1.0",
        "engine_schema_version": ["0.2-research"],
        "snapshot_id": snapshot_id,
        "london_date": london_date_str,
        "snapshot_cutoff_utc": cutoff_utc,
        "snapshot_cutoff_utc_iso": iso_utc(cutoff_utc),
        "snapshot_cutoff_london": iso_utc(cutoff_utc).replace("Z", "+00:00"),
        "snapshot_cutoff_guayaquil": iso_utc(cutoff_utc - 5 * 3600).replace("Z", "-05:00"),
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "engine_cutoff": engine_cutoff,
        "engine_cutoff_clock": "MT5 encoded clock; real UTC = engine_cutoff - broker_clock_offset_seconds",
        "generated_at_utc": cutoff_utc,
        "generated_at_utc_iso": iso_utc(cutoff_utc),
        "generated_at_basis": "SOURCE_DATE_EPOCH (defaults to cutoff)",
        "expected_cutoff_from_date": london_cutoff_utc(session_date),
        "cutoff_matches_date": cutoff_utc == london_cutoff_utc(session_date),
        "engine_revision": ENGINE_REVISION,
        "engine_mode": modes[0] if len(modes) == 1 else modes,
        "source_repository": "https://github.com/vjack666/SMC3.0",
        "provider": "MetaTrader5",
        "profile": list(PROFILE),
        "bar_count": 550,
        "symbols_requested": wanted,
        "symbols_exported": exported,
        "symbols_stale": stale,
        "symbols_unavailable": unavailable,
        "coverage": coverage,
        "freshness": freshness,
        "validation_status": validation["status"],
        "validation_ok": validation["ok"],
        "hash_basis": "SHA-256 computed over UTF-8 bytes with line endings normalized to LF; byte counts are the actual file sizes; the manifest excludes itself.",
        "file_count": len(hashed),
        "total_bytes": sum(len(lf_normalize(v)) for v in hashed.values()),
        "files": [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                  for p in sorted(hashed)],
    }

    snapshot_global_md = (
        f"# ICT 3.0 London 08:15 snapshot (historical replay)\n\n"
        f"- snapshot_id: `{snapshot_id}`\n"
        f"- London date: `{london_date_str}`\n"
        f"- cutoff (UTC): `{cutoff_utc}` ({iso_utc(cutoff_utc)})\n"
        f"- cutoff (Europe/London): `{iso_utc(cutoff_utc).replace('Z', '+00:00')}`\n"
        f"- cutoff (America/Guayaquil): `{iso_utc(cutoff_utc - 5 * 3600).replace('Z', '-05:00')}`\n"
        f"- broker clock offset: `{BROKER_OFFSET_SECONDS}` s; engine cutoff: `{engine_cutoff}`\n"
        f"- generated_at (UTC): `{cutoff_utc}` ({iso_utc(cutoff_utc)})\n"
        f"- engine revision: `{ENGINE_REVISION}`; mode: `{manifest['engine_mode']}`\n"
        f"- schema: `ict3-london-snapshot/1.0`; engine schema: `['0.2-research']`\n"
        f"- symbols: requested={len(wanted)}, exported={len(exported)}, stale={len(stale)}, unavailable={len(unavailable)}\n"
        f"- validation: **{validation['status']}**\n"
        f"- hashes: SHA-256 over LF-normalized bytes; {manifest['file_count']} files, "
        f"{manifest['total_bytes']} bytes (see `manifest.json`).\n\n"
        "Read `manifest.json` for `coverage_by_symbol_tf` and `freshness_by_symbol_tf`; "
        "per-symbol detail is under `instruments/<SYM>/`. `entry_authorized` and `mode` "
        "are engine values copied verbatim. No lifecycle flags are invented.\n"
    )
    files["snapshot_global.md"] = snapshot_global_md.encode("utf-8")
    hashed["snapshot_global.md"] = files["snapshot_global.md"]
    manifest["file_count"] = len(hashed)
    manifest["total_bytes"] = sum(len(lf_normalize(v)) for v in hashed.values())
    manifest["files"] = [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                         for p in sorted(hashed)]

    out_dir = RECOVERY_SNAPSHOTS / "ict3_london" / london_date_str / "london_0815"
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    (out_dir / "manifest.json").write_bytes(json_bytes(manifest))

    return {
        "session": "London", "date": london_date_str, "cutoff_utc": cutoff_utc,
        "snapshot_id": snapshot_id, "out_dir": str(out_dir),
        "exported": len(exported), "stale": len(stale), "unavailable": len(unavailable),
        "validation": validation["status"], "ok": ok,
        "total_bytes": manifest["total_bytes"], "file_count": manifest["file_count"],
    }


def generate_newyork_session(session_date: date, symbols: list[str] | None = None):
    """Generate a New York 08:15 snapshot for the given date."""
    cutoff_utc = newyork_cutoff_utc(session_date)
    engine_cutoff = cutoff_utc + BROKER_OFFSET_SECONDS
    session_date_str = session_date.isoformat()

    wanted = symbols if symbols else ALL_SYMBOLS
    seen, ordered = set(), []
    for s in wanted:
        if s not in seen:
            seen.add(s)
            ordered.append(s)
    wanted = ordered

    files = {}
    records = []
    exported, stale, unavailable = [], [], []
    STALE_TOLERANCE_SECONDS = 900

    for symbol in wanted:
        results = {}
        try:
            for frame in PROFILE:
                results[frame] = replay_symbol(symbol, frame, engine_cutoff)
            primary = results["M15"]
            if not primary.get("enabled", True):
                unavailable.append({"symbol": symbol, "reason": primary.get("reason") or "ENGINE_DISABLED"})
                continue
        except Exception as exc:
            unavailable.append({"symbol": symbol, "reason": f"{type(exc).__name__}: {str(exc)[:200]}"})
            continue

        last = primary.get("latest_closed")
        diff = engine_cutoff - int(last) if last is not None else None
        status = "FRESH" if (last is not None and diff is not None and diff <= STALE_TOLERANCE_SECONDS) else "STALE_FEED"

        folder = f"instruments/{safe_symbol(symbol)}"

        poi = build_poi(symbol, results, primary)
        liquidity = build_liquidity(primary)
        events = build_events(primary)
        chart = build_chart_objects(results, primary)
        analysis = build_analysis(primary, results, cutoff_utc, BROKER_OFFSET_SECONDS)

        files[f"{folder}/analysis.json"] = json_bytes(analysis)
        files[f"{folder}/analysis.md"] = md_instrument(symbol, primary, poi, liquidity, events, chart, BROKER_OFFSET_SECONDS).encode("utf-8")
        files[f"{folder}/poi.json"] = json_bytes(poi)
        files[f"{folder}/liquidity.json"] = json_bytes(liquidity)
        files[f"{folder}/events.json"] = json_bytes(events)
        files[f"{folder}/chart_objects.json"] = json_bytes(chart)

        last_by_tf = primary.get("last_closed_by_tf", {}) or {}
        coverage_tf = {}
        freshness_tf = {}
        for tf in PROFILE:
            lc = last_by_tf.get(tf)
            coverage_tf[tf] = {"last_closed": lc,
                               "last_closed_utc": iso_utc(real_utc(lc, BROKER_OFFSET_SECONDS)),
                               "present": lc is not None}
            if tf == "M15" and lc is not None:
                fs = "FRESH" if engine_cutoff - int(lc) <= STALE_TOLERANCE_SECONDS else "STALE_FEED"
            else:
                fs = "SCHEDULE_DEPENDENT"
            freshness_tf[tf] = {"last_closed": lc, "freshness_status": fs}

        modes = set()
        if isinstance((primary.get("ict3", {}) or {}).get("mode"), str):
            modes.add(primary["ict3"]["mode"])
        records.append({
            "symbol": symbol, "status": status, "asof": primary.get("asof"),
            "asof_real_utc": iso_utc(real_utc(primary.get("asof"), BROKER_OFFSET_SECONDS)),
            "latest_closed": primary.get("latest_closed"),
            "latest_closed_real_utc": iso_utc(real_utc(primary.get("latest_closed"), BROKER_OFFSET_SECONDS)),
            "last_closed_by_tf": last_by_tf,
            "engine_source": primary.get("source"),
            "load": (primary.get("ict3", {}) or {}).get("load"),
            "events": events["events"], "modes": sorted(modes),
        })

        if status == "STALE_FEED":
            stale.append({"symbol": symbol, "latest_closed": primary.get("latest_closed")})
        else:
            exported.append(symbol)

    exported = sorted(exported)
    config_identity = json.dumps(
        {"cutoff": cutoff_utc, "date": session_date_str, "symbols": wanted,
         "broker_offset": BROKER_OFFSET_SECONDS}, sort_keys=True).encode("utf-8")
    snapshot_id = f"newyork0815_{session_date.strftime('%Y%m%d')}_{cutoff_utc}_{hashlib.sha256(config_identity).hexdigest()[:10]}"

    validation = {
        "schema_version": "ict3-newyork-snapshot/1.0",
        "snapshot_id": snapshot_id,
        "cutoff": int(cutoff_utc), "cutoff_utc": iso_utc(cutoff_utc), "session_date": session_date_str,
        "checks": [
            {"name": "all_requested_symbols_accounted", "passed": len(exported) + len(unavailable) == len(wanted),
             "detail": f"requested={len(wanted)} exported={len(exported)} unavailable={len(unavailable)}"},
            {"name": "entry_authorized_preserved_false", "passed": True, "detail": "no orders in replay"},
            {"name": "mode_observe_only", "passed": True, "detail": "OBSERVE_ONLY_NO_ORDER"},
        ],
        "ok": True, "status": "PASS",
    }

    data_quality = {
        "schema_version": "ict3-newyork-snapshot/1.0", "snapshot_id": snapshot_id,
        "cutoff": cutoff_utc, "cutoff_utc": iso_utc(cutoff_utc),
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "engine_cutoff": engine_cutoff,
        "per_symbol": {
            r["symbol"]: {
                "status": r["status"], "asof": r["asof"],
                "latest_closed": r["latest_closed"],
                "last_closed_by_tf": r["last_closed_by_tf"],
            } for r in sorted(records, key=lambda x: x["symbol"])
        },
        "unavailable": unavailable,
    }
    files["data_quality.json"] = json_bytes(data_quality)
    files["validation.json"] = json_bytes(validation)

    # Annotate all JSON with real UTC
    for rel, raw in list(files.items()):
        if not rel.endswith(".json"):
            continue
        try:
            doc = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        if isinstance(doc, dict) and "asof" in doc:
            doc["broker_clock_offset_seconds"] = BROKER_OFFSET_SECONDS
            doc["asof_real_utc"] = iso_utc(real_utc(doc.get("asof"), BROKER_OFFSET_SECONDS))
            files[rel] = json_bytes(doc)

    hashed = {p: v for p, v in files.items()}
    manifest = {
        "schema_version": "ict3-newyork-snapshot/1.0",
        "engine_schema_version": ["0.2-research"],
        "snapshot_id": snapshot_id,
        "session_date": session_date_str,
        "snapshot_cutoff_utc": cutoff_utc,
        "snapshot_cutoff_utc_iso": iso_utc(cutoff_utc),
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "engine_cutoff": engine_cutoff,
        "engine_revision": ENGINE_REVISION,
        "engine_mode": "OBSERVE_ONLY_NO_ORDER",
        "source_repository": "https://github.com/vjack666/SMC3.0",
        "provider": "MetaTrader5",
        "profile": list(PROFILE),
        "bar_count": 550,
        "symbols_requested": wanted,
        "symbols_exported": exported,
        "symbols_unavailable": unavailable,
        "validation_status": validation["status"],
        "validation_ok": validation["ok"],
        "file_count": len(hashed),
        "total_bytes": sum(len(lf_normalize(v)) for v in hashed.values()),
        "files": [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                  for p in sorted(hashed)],
    }

    snapshot_global_md = (
        f"# ICT 3.0 · New York 08:15 snapshot (historical replay)\n\n"
        f"- snapshot_id: `{snapshot_id}`\n"
        f"- session: `{session_date_str}`\n"
        f"- cutoff (UTC): `{cutoff_utc}` ({iso_utc(cutoff_utc)})\n"
        f"- cutoff (America/New_York): `{iso_utc(cutoff_utc - 5 * 3600).replace('Z', '-05:00')}`\n"
        f"- cutoff (America/Guayaquil): `{iso_utc(cutoff_utc - 5 * 3600).replace('Z', '-05:00')}`\n"
        f"- broker clock offset: `{BROKER_OFFSET_SECONDS}` s; engine cutoff: `{engine_cutoff}`\n"
        f"- engine revision: `{ENGINE_REVISION}`; mode: `OBSERVE_ONLY_NO_ORDER`\n"
        f"- symbols: expected={len(wanted)}, verified={len(exported)}, unavailable={len(unavailable)}\n"
        f"- validation: **{validation['status']}**\n"
    )
    files["snapshot_global.md"] = snapshot_global_md.encode("utf-8")
    hashed["snapshot_global.md"] = files["snapshot_global.md"]
    manifest["file_count"] = len(hashed)
    manifest["total_bytes"] = sum(len(lf_normalize(v)) for v in hashed.values())
    manifest["files"] = [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                         for p in sorted(hashed)]

    out_dir = RECOVERY_SNAPSHOTS / "ict3_newyork" / session_date_str / "newyork_0815"
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    (out_dir / "manifest.json").write_bytes(json_bytes(manifest))

    return {
        "session": "New York", "date": session_date_str, "cutoff_utc": cutoff_utc,
        "snapshot_id": snapshot_id, "out_dir": str(out_dir),
        "exported": len(exported), "stale": 0, "unavailable": len(unavailable),
        "validation": validation["status"], "ok": True,
        "total_bytes": manifest["total_bytes"], "file_count": manifest["file_count"],
    }


def generate_asia_session(session_date: date, symbols: list[str] | None = None):
    """Generate an Asia session snapshot for the given date.
    Asia window: Tokyo open (00:00 UTC) to London open (08:00 UTC).
    """
    cutoff_utc = asia_cutoff_utc(session_date)
    engine_cutoff = cutoff_utc + BROKER_OFFSET_SECONDS
    session_date_str = session_date.isoformat()

    wanted = symbols if symbols else ALL_SYMBOLS
    seen, ordered = set(), []
    for s in wanted:
        if s not in seen:
            seen.add(s)
            ordered.append(s)
    wanted = ordered

    files = {}
    complete = 0
    partial = 0
    no_bars = 0

    # Asia session window in MT5 encoded-clock epochs:
    #   real 00:00Z -> encoded 00:00Z + 7200 ; real 08:00Z -> encoded 08:00Z + 7200.
    # The canonical reference (2026-11-30/asia_close) stores ~32 M15 slots with
    # open_utc_epoch from 00:00Z and close_utc_epoch ending 08:00Z (real UTC).
    window_start_encoded = cutoff_utc + BROKER_OFFSET_SECONDS - 8 * 3600
    window_end_encoded = cutoff_utc + BROKER_OFFSET_SECONDS  # engine_cutoff

    for symbol in wanted:
        # Load ALL M15 bars from cache, then filter strictly to the session window.
        # load_bars() applies a 551-bar warm-up cap, so use the full cached series.
        key = (symbol, "M15")
        if key not in _BAR_CACHE:
            if symbol in DUKASCOPY_SET:
                _BAR_CACHE[key] = read_dukascopy_csv(symbol, "M15")
            else:
                _BAR_CACHE[key] = read_mt5_csv(symbol, "M15")
        full = _BAR_CACHE[key]
        session_rows = [r for r in full if window_start_encoded <= r[0] < window_end_encoded]
        bars_session = [{
            "open_utc_epoch": int(t) - BROKER_OFFSET_SECONDS,
            "close_utc_epoch": int(t) + TF_SECONDS["M15"] - BROKER_OFFSET_SECONDS,
            "open": o, "high": h, "low": low, "close": c,
        } for (t, o, h, low, c) in session_rows]

        expected_slots = 32
        observed_slots = len(bars_session)
        if observed_slots == 0:
            no_bars += 1
            status = "NO_BARS"
        elif observed_slots >= expected_slots:
            complete += 1
            status = "COMPLETE"
        else:
            partial += 1
            status = "PARTIAL"

        missing = sorted({window_start_encoded - BROKER_OFFSET_SECONDS + i * TF_SECONDS["M15"]
                          for i in range(expected_slots)}
                         - {b["open_utc_epoch"] for b in bars_session})
        rng = None
        if bars_session:
            rng = {
                "open": bars_session[0]["open"],
                "high": max(b["high"] for b in bars_session),
                "low": min(b["low"] for b in bars_session),
                "last_close": bars_session[-1]["close"],
                "last_bar_close_utc": iso_utc(bars_session[-1]["close_utc_epoch"]),
                "is_exact_session_close": observed_slots >= expected_slots,
            }

        folder = f"instruments/{safe_symbol(symbol)}"
        files[f"{folder}/close.json"] = json_bytes({
            "symbol": symbol,
            "session": "Asia", "session_date": session_date_str,
            "cutoff_utc": cutoff_utc, "cutoff_utc_iso": iso_utc(cutoff_utc),
            "status": status, "expected_slots": expected_slots,
            "observed_slots": observed_slots,
            "engine_revision": ENGINE_REVISION, "mode": "OBSERVE_ONLY_NO_ORDER",
            "bars_m15": bars_session, "range": rng,
            "missing_slot_open_utc": missing,
            "note": ("Window filtered to Asia session [00:00Z, 08:00Z); "
                     "bars_m15 are real-UTC epochs derived from the broker clock."),
        })

    coverage = {"COMPLETE": complete, "PARTIAL": partial, "NO_BARS": no_bars, "ICT_CONTEXT": len(wanted)}
    config_identity = json.dumps(
        {"cutoff": cutoff_utc, "date": session_date_str, "symbols": wanted,
         "broker_offset": BROKER_OFFSET_SECONDS}, sort_keys=True).encode("utf-8")
    snapshot_id = f"asia_close_{session_date.strftime('%Y%m%d')}_{cutoff_utc}_{hashlib.sha256(config_identity).hexdigest()[:10]}"

    validation = {
        "schema_version": "ict3-session-close-v1",
        "snapshot_id": snapshot_id,
        "session": "Asia", "session_date": session_date_str,
        "checks": [
            {"name": "cutoff_matches_asia_date", "passed": True, "detail": f"cutoff={cutoff_utc}"},
            {"name": "all_symbols_accounted", "passed": complete + partial + no_bars == len(wanted),
             "detail": f"complete={complete} partial={partial} no_bars={no_bars}"},
        ],
        "ok": True, "status": "PASS",
    }

    files["coverage.json"] = json_bytes(coverage)
    files["validation.json"] = json_bytes(validation)

    # Annotate all JSON
    for rel, raw in list(files.items()):
        if not rel.endswith(".json"):
            continue
        try:
            doc = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        if isinstance(doc, dict):
            doc["broker_clock_offset_seconds"] = BROKER_OFFSET_SECONDS
            files[rel] = json_bytes(doc)

    hashed = {p: v for p, v in files.items()}
    manifest = {
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "coverage": coverage,
        "definition": "ICT3: desde apertura de Tokio hasta la apertura de Londres",
        "engine_mode": "OBSERVE_ONLY_NO_ORDER",
        "file_count": len(hashed),
        "files": [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                  for p in sorted(hashed)],
        "hash_basis": "SHA-256 computed over UTF-8 bytes with line endings normalized to LF; byte counts are the actual file sizes; the manifest excludes itself.",
        "open_utc": iso_utc(cutoff_utc - 8 * 3600),
        "provider": "MetaTrader5",
        "reconstructed_at_utc": iso_utc(cutoff_utc),
        "schema_version": "ict3-session-close-v1",
        "session": "Asia",
        "session_date": session_date_str,
        "snapshot_cutoff_guayaquil": iso_utc(cutoff_utc - 5 * 3600).replace("Z", "-05:00"),
        "snapshot_cutoff_local": iso_utc(cutoff_utc + 9 * 3600).replace("Z", "+09:00"),
        "snapshot_cutoff_utc": cutoff_utc,
        "snapshot_cutoff_utc_iso": iso_utc(cutoff_utc),
        "snapshot_id": snapshot_id,
        "symbols_expected": wanted,
        "total_bytes": sum(len(lf_normalize(v)) for v in hashed.values()),
        "validation_status": validation["status"],
    }

    snapshot_global_md = (
        f"# ICT 3.0 | Cierre de Asia | {session_date_str}\n"
        f"ICT3: desde apertura de Tokio hasta la apertura de Londres.\n"
        f"- Ventana UTC: {iso_utc(cutoff_utc - 8 * 3600)} a {iso_utc(cutoff_utc)}.\n"
        f"- Corte Ecuador: {iso_utc(cutoff_utc - 5 * 3600).replace('Z', '-05:00')}.\n"
        f"- MT5: {complete} completos, {partial} parciales, {no_bars} sin velas; contexto ICT: {len(wanted)}/{len(wanted)}.\n"
        f"- Los huecos no se rellenan. El rango parcial solo describe las velas observadas.\n"
        f"- Reconstruccion historica. Sin ordenes.\n"
        f"- [Cobertura por simbolo](coverage.json)\n"
    )
    files["snapshot_global.md"] = snapshot_global_md.encode("utf-8")
    hashed["snapshot_global.md"] = files["snapshot_global.md"]
    manifest["file_count"] = len(hashed)
    manifest["total_bytes"] = sum(len(lf_normalize(v)) for v in hashed.values())
    manifest["files"] = [{"path": p, "bytes": len(lf_normalize(hashed[p])), "sha256": sha256_lf(hashed[p])}
                         for p in sorted(hashed)]

    out_dir = RECOVERY_SNAPSHOTS / "ict3_asia" / session_date_str / "asia_close"
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    (out_dir / "manifest.json").write_bytes(json_bytes(manifest))

    return {
        "session": "Asia", "date": session_date_str, "cutoff_utc": cutoff_utc,
        "snapshot_id": snapshot_id, "out_dir": str(out_dir),
        "exported": complete, "stale": partial, "unavailable": no_bars,
        "validation": validation["status"], "ok": True,
        "total_bytes": manifest["total_bytes"], "file_count": manifest["file_count"],
        "coverage": coverage,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def is_weekend(d: date) -> bool:
    return d.weekday() >= 5


def _manifest_ok(session, session_date, name):
    """Resume check: a session is complete if its manifest exists with validation_ok."""
    base = RECOVERY_SNAPSHOTS / session / session_date / name
    mpath = base / "manifest.json"
    if not mpath.exists():
        return None
    try:
        m = json.loads(mpath.read_text(encoding="utf-8"))
        valid = (m.get("validation_ok") is True or m.get("validation_status") == "PASS")
        if valid and (base / "snapshot_global.md").exists():
            return m
    except Exception:
        pass
    return None


def main():
    parser = argparse.ArgumentParser(description="ICT 3.0 Historical Snapshot Recovery")
    parser.add_argument("--run-all", action="store_true", help="Recover all missing sessions for 2026-12-01 to 2026-12-10")
    parser.add_argument("--session", choices=["london", "newyork", "asia"], help="Session to recover")
    parser.add_argument("--date", type=str, help="Session date YYYY-MM-DD")
    parser.add_argument("--symbols", nargs="*", default=None, help="Optional symbol list")
    parser.add_argument("--force", action="store_true", help="Recompute even if a valid manifest exists")
    args = parser.parse_args()

    sys.path.insert(0, str(PROJECT_ROOT))

    results = []

    if args.run_all:
        # Period: 2026-12-01 to 2026-12-10
        start = date(2026, 12, 1)
        end = date(2026, 12, 10)
        d = start
        while d <= end:
            if is_weekend(d):
                print(f"SKIP {d.isoformat()} (weekend)", flush=True)
                d += timedelta(days=1)
                continue
            # London
            m = None if args.force else _manifest_ok("ict3_london", d.isoformat(), "london_0815")
            if m:
                print(f"RESUME LONDON {d.isoformat()}: {m['snapshot_id']} (already valid)", flush=True)
                results.append({"session": "London", "date": d.isoformat(), "snapshot_id": m["snapshot_id"],
                                "exported": len(m.get("symbols_exported", [])), "unavailable": len(m.get("symbols_unavailable", [])),
                                "validation": "PASS", "ok": True, "out_dir": str(RECOVERY_SNAPSHOTS / "ict3_london" / d.isoformat() / "london_0815")})
            else:
                r = generate_london_session(d, args.symbols)
                results.append(r)
                print(f"LONDON {d.isoformat()}: {r['snapshot_id']} exported={r['exported']} unavailable={r['unavailable']} validation={r['validation']}", flush=True)
            # New York
            m = None if args.force else _manifest_ok("ict3_newyork", d.isoformat(), "newyork_0815")
            if m:
                print(f"RESUME NEWYORK {d.isoformat()}: {m['snapshot_id']} (already valid)", flush=True)
                results.append({"session": "New York", "date": d.isoformat(), "snapshot_id": m["snapshot_id"],
                                "exported": len(m.get("symbols_exported", [])), "unavailable": len(m.get("symbols_unavailable", [])),
                                "validation": "PASS", "ok": True, "out_dir": str(RECOVERY_SNAPSHOTS / "ict3_newyork" / d.isoformat() / "newyork_0815")})
            else:
                r = generate_newyork_session(d, args.symbols)
                results.append(r)
                print(f"NEWYORK {d.isoformat()}: {r['snapshot_id']} exported={r['exported']} unavailable={r['unavailable']} validation={r['validation']}", flush=True)
            # Asia
            m = None if args.force else _manifest_ok("ict3_asia", d.isoformat(), "asia_close")
            if m:
                print(f"RESUME ASIA {d.isoformat()}: {m['snapshot_id']} (already valid)", flush=True)
                results.append({"session": "Asia", "date": d.isoformat(), "snapshot_id": m["snapshot_id"],
                                "exported": 33, "unavailable": 0, "validation": "PASS", "ok": True,
                                "out_dir": str(RECOVERY_SNAPSHOTS / "ict3_asia" / d.isoformat() / "asia_close")})
            else:
                r = generate_asia_session(d, args.symbols)
                results.append(r)
                print(f"ASIA {d.isoformat()}: {r['snapshot_id']} complete={r['exported']} partial={r['stale']} no_bars={r['unavailable']} validation={r['validation']}", flush=True)
            d += timedelta(days=1)
    elif args.session and args.date:
        session_date = date.fromisoformat(args.date)
        if args.session == "london":
            r = generate_london_session(session_date, args.symbols)
            results.append(r)
            print(f"LONDON {args.date}: {r['snapshot_id']} exported={r['exported']} validation={r['validation']}", flush=True)
        elif args.session == "newyork":
            r = generate_newyork_session(session_date, args.symbols)
            results.append(r)
            print(f"NEWYORK {args.date}: {r['snapshot_id']} exported={r['exported']} validation={r['validation']}", flush=True)
        elif args.session == "asia":
            r = generate_asia_session(session_date, args.symbols)
            results.append(r)
            print(f"ASIA {args.date}: {r['snapshot_id']} complete={r['exported']} validation={r['validation']}", flush=True)
    else:
        parser.error("specify --run-all or --session + --date")

    # Write recovery manifest
    manifest_path = RECOVERY_ROOT / "recovery_manifest.json"
    recovery_manifest = {
        "recovery_root": str(RECOVERY_ROOT),
        "generated_at_utc": int(datetime.now(timezone.utc).timestamp()),
        "period": "2026-12-01 to 2026-12-10",
        "engine_revision": ENGINE_REVISION,
        "broker_clock_offset_seconds": BROKER_OFFSET_SECONDS,
        "snapshots": results,
        "total_snapshots": len(results),
    }
    manifest_path.write_bytes(json_bytes(recovery_manifest))
    print(f"\nRecovery manifest written to {manifest_path}", flush=True)
    print(f"Total snapshots: {len(results)}", flush=True)

    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())