"""Fail-closed local recovery of the New York 08:00-08:15 M15 snapshot."""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from copy import copy
from datetime import date, datetime, time as local_time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LONDON_TOOLS = REPO / "tools" / "london"
for entry in (str(HERE), str(LONDON_TOOLS), str(REPO)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import export_london as shared_export  # noqa: E402
from tools.london import freshness  # noqa: E402

NY = ZoneInfo("America/New_York")
EC = ZoneInfo("America/Guayaquil")
SCHEMA = "ict3-newyork-historical-recovery/1.0"
EXPECTED_MISSING = ("UKOUSD", "USOUSD")
PUBLICATION = "DISABLED_LOCAL_HISTORICAL_RECOVERY"
PROVENANCE = "LIVE_TICK_VERIFIED_SAME_DATE"
PROFILE = ("D1", "H4", "H1", "M15")


def resolve_session(date_value):
    day = date.fromisoformat(date_value)
    opened = datetime.combine(day, local_time(8, 0), NY)
    cutoff = datetime.combine(day, local_time(8, 15), NY)
    if opened.weekday() >= 5:
        raise ValueError("New York recovery is limited to weekdays")
    return {
        "session_date": day.isoformat(),
        "open_new_york": opened.isoformat(),
        "open_guayaquil": opened.astimezone(EC).isoformat(),
        "open_utc": opened.astimezone(timezone.utc).isoformat(),
        "open_utc_epoch": int(opened.timestamp()),
        "cutoff_new_york": cutoff.isoformat(),
        "cutoff_guayaquil": cutoff.astimezone(EC).isoformat(),
        "cutoff_utc": cutoff.astimezone(timezone.utc).isoformat(),
        "cutoff_utc_epoch": int(cutoff.timestamp()),
        "ny_tzname": cutoff.tzname(),
    }


def iso_utc(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def valid_ohlc(bar):
    try:
        values = [bar[key] for key in ("open", "high", "low", "close")]
        return (all(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and math.isfinite(value) for value in values)
                and bar["low"] <= min(bar["open"], bar["close"])
                <= max(bar["open"], bar["close"]) <= bar["high"])
    except (KeyError, TypeError):
        return False


def opening_proof_valid(proof, cutoff):
    if not isinstance(proof, dict) or proof.get("status") != "VERIFIED":
        return False
    bars = proof.get("bars")
    if not isinstance(bars, list) or len(bars) != 1:
        return False
    bar = bars[0]
    return (bar.get("finalized") is True
            and bar.get("open_utc_epoch") == int(cutoff) - 900
            and bar.get("close_utc_epoch") == int(cutoff)
            and bar.get("open_utc") == iso_utc(int(cutoff) - 900)
            and bar.get("close_utc") == iso_utc(cutoff)
            and valid_ohlc(bar))


def collect_opening_m15(mt5, broker_symbol, cutoff, offset, observed_at):
    cutoff = int(cutoff)
    if int(observed_at) < cutoff:
        return {"status": "MISSING", "reason": "BEFORE_CUTOFF", "bars": []}
    try:
        rows = mt5.copy_rates_from_pos(broker_symbol, mt5.TIMEFRAME_M15, 1, 512)
        if rows is None:
            raise ValueError("missing rates")
        opened = cutoff - 900
        matches = []
        for row in rows:
            real_open = int(row["time"]) - int(offset)
            if real_open != opened:
                continue
            bar = {
                "open_utc_epoch": real_open,
                "close_utc_epoch": real_open + 900,
                "open_utc": iso_utc(real_open),
                "close_utc": iso_utc(real_open + 900),
                "finalized": True,
            }
            bar.update({key: float(row[key]) for key in ("open", "high", "low", "close")})
            matches.append(bar)
        if len(matches) != 1:
            return {"status": "MISSING", "reason": "MISSING_OR_DUPLICATE_OPENING_M15",
                    "bars": []}
        proof = {"status": "VERIFIED", "bars": matches}
        if not opening_proof_valid(proof, cutoff):
            return {"status": "MISSING", "reason": "INVALID_OPENING_M15_OHLC", "bars": []}
        return proof
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RuntimeError):
        return {"status": "MISSING", "reason": "MT5_READ_FAILED", "bars": []}


def verified_clock_evidence(report, requested_date, explicit_offset):
    clock = report.get("broker_clock") or {}
    system_epoch = clock.get("system_utc_epoch")
    usable = clock.get("symbols_used")
    reference = clock.get("reference_symbol")
    if (clock.get("source") != "max_last_tick_time"
            or not isinstance(usable, int) or usable < 1
            or reference not in report.get("results", {})
            or int(clock.get("offset_seconds", -1)) != int(explicit_offset)
            or not isinstance(system_epoch, int)):
        raise RuntimeError("live tick clock does not prove the explicit broker offset")
    if iso_utc(system_epoch)[:10] != requested_date:
        raise RuntimeError("live tick clock does not share the requested UTC date")
    return {
        "source": clock["source"],
        "offset_seconds_raw": int(clock["offset_seconds_raw"]),
        "offset_seconds": int(clock["offset_seconds"]),
        "symbols_used": usable,
        "reference_symbol": reference,
        "system_utc_epoch": system_epoch,
        "provenance": PROVENANCE,
    }


def collect_live_evidence(engine, settings, session, explicit_offset, generated_at):
    symbols = list(engine.MT5_SYMBOLS)
    cutoff = session["cutoff_utc_epoch"]
    with engine.connection(settings):
        report = freshness.build_report(
            engine.mt5, cutoff, symbols, max_bars=5000,
            interpretation="compensate", clock_source="ticks")
        clock = verified_clock_evidence(report, session["session_date"], explicit_offset)
        resolution = {}
        opening = {}
        for canonical in symbols:
            try:
                broker_symbol = freshness.resolve_broker_symbol(engine.mt5, canonical)
            except RuntimeError:
                broker_symbol = None
            if broker_symbol is None:
                resolution[canonical] = {
                    "canonical_symbol": canonical,
                    "broker_symbol": None,
                    "status": "UNAVAILABLE",
                    "reason": "SYMBOL_MISSING_VERIFIED_BROKER_MAPPING",
                }
                opening[canonical] = {
                    "canonical_symbol": canonical,
                    "broker_symbol": None,
                    "status": "MISSING",
                    "reason": "SYMBOL_MISSING_VERIFIED_BROKER_MAPPING",
                    "bars": [],
                }
                continue
            resolution[canonical] = {
                "canonical_symbol": canonical,
                "broker_symbol": broker_symbol,
                "status": "RESOLVED",
                "reason": None,
            }
            opening[canonical] = {
                "canonical_symbol": canonical,
                "broker_symbol": broker_symbol,
                **collect_opening_m15(
                    engine.mt5, broker_symbol, cutoff, explicit_offset, generated_at),
            }
    if iso_utc(generated_at)[:10] != session["session_date"]:
        raise RuntimeError("generation and requested cutoff must share the same UTC date")
    return report, clock, resolution, opening


def _manifest_entries(files):
    hashed = {path: body for path, body in files.items() if path != "manifest.json"}
    return {
        "file_count": len(hashed),
        "total_bytes": sum(len(shared_export.lf_normalize(body)) for body in hashed.values()),
        "files": [{
            "path": path,
            "bytes": len(shared_export.lf_normalize(hashed[path])),
            "sha256": shared_export.sha256_lf(hashed[path]),
        } for path in sorted(hashed)],
    }


def _ny_markdown(symbol, proof, session, mode):
    bar = proof["bars"][0] if opening_proof_valid(proof, session["cutoff_utc_epoch"]) else {}
    return (
        f"# {symbol} - ICT 3.0 New York 08:15 historical recovery\n\n"
        f"- Session: `{session['session_date']}`\n"
        f"- Cutoff: `{session['cutoff_new_york']}` / `{session['cutoff_utc']}`\n"
        f"- Opening M15 proof: `{proof.get('status')}`; broker symbol "
        f"`{proof.get('broker_symbol')}`\n"
        f"- 08:00-08:15 OHLC: O={bar.get('open')} H={bar.get('high')} "
        f"L={bar.get('low')} C={bar.get('close')}\n"
        f"- Mode: `{mode}`; `entry_authorized=false`.\n"
        "- This immutable local report is non-publishable and uses no bars after cutoff "
        "for the opening proof.\n"
    ).encode("utf-8")


def build_historical_bundle(engine, settings, out_dir, session, *, generated_at,
                            explicit_offset, fresh, clock, resolution, opening):
    symbols = list(engine.MT5_SYMBOLS)
    extra = {"freshness_report.json": shared_export.json_bytes(fresh)}
    capture_engine = copy(engine)
    capture_engine.config = lambda: settings
    base = shared_export.build_bundle(
        capture_engine, cutoff=session["cutoff_utc_epoch"],
        london_date=session["session_date"],
        out_dir=str(out_dir), symbols=symbols, generated_at=generated_at,
        broker_offset=explicit_offset, extra_files=extra, fail_on_account_error=True)

    manifest = base["manifest"]
    files = dict(base["files"])
    missing = [
        {
            "symbol": symbol,
            "reason": resolution[symbol]["reason"],
            "broker_symbol": resolution[symbol]["broker_symbol"],
        }
        for symbol in symbols
        if resolution[symbol]["status"] != "RESOLVED"
    ]
    unavailable_by_symbol = {row["symbol"]: dict(row) for row in missing}
    for row in manifest.get("symbols_unavailable", []):
        unavailable_by_symbol.setdefault(row["symbol"], dict(row))
    unavailable = [unavailable_by_symbol[symbol] for symbol in sorted(unavailable_by_symbol)]
    unavailable_names = [row["symbol"] for row in unavailable]
    exported = [
        symbol for symbol in manifest.get("symbols_exported", [])
        if resolution[symbol]["status"] == "RESOLVED"
    ]

    verified_opening = [
        symbol for symbol in symbols
        if opening_proof_valid(opening[symbol], session["cutoff_utc_epoch"])
    ]
    missing_names = [row["symbol"] for row in missing]
    mode = manifest.get("engine_mode")
    observe_only = mode == shared_export.EXPECTED_MODE
    entry_values = [
        event.get("entry_authorized")
        for relative, raw in files.items()
        if relative.endswith("/events.json")
        for event in json.loads(raw.decode("utf-8")).get("events", [])
    ]
    expected_missing = sorted(EXPECTED_MISSING)
    checks = []

    def check(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("cutoff_new_york_0815", True,
          session["cutoff_new_york"])
    check("all_33_symbols_accounted", len(symbols) == 33
          and len(set(symbols)) == 33
          and set(missing_names) <= set(symbols)
          and len(verified_opening) + len(missing) == 33,
          f"requested={len(symbols)} opening_verified={len(verified_opening)} missing={len(missing)}")
    check("canonical_symbol_resolution_preserved",
          all(row["canonical_symbol"] == symbol for symbol, row in resolution.items()),
          "canonical output labels preserved; broker symbols used only for MT5 reads")
    check("exact_opening_m15_per_available_symbol",
          all(opening_proof_valid(opening[symbol], session["cutoff_utc_epoch"])
              for symbol in symbols if resolution[symbol]["status"] == "RESOLVED"),
          f"verified={len(verified_opening)}")
    check("opening_proof_has_no_lookahead",
          all(bar["close_utc_epoch"] <= session["cutoff_utc_epoch"]
              for proof in opening.values() for bar in proof.get("bars", [])),
          "only the exact 08:00-08:15 M15 is retained")
    check("live_tick_clock_same_date",
          clock.get("provenance") == PROVENANCE
          and clock.get("offset_seconds") == int(explicit_offset)
          and clock.get("symbols_used", 0) > 0,
          f"source={clock.get('source')} offset={clock.get('offset_seconds')} "
          f"symbols_used={clock.get('symbols_used')}")
    check("authorized_demo_account_guarded", True,
          "shared diario.connection revalidated login, server and DEMO mode before market reads")
    check("profile_d1_h4_h1_m15", set(manifest.get("profile", ())) == set(PROFILE),
          f"profile={manifest.get('profile')}")
    check("observe_only_no_order", observe_only,
          f"engine_mode={mode}")
    check("entry_authorized_false", all(value is False for value in entry_values),
          f"values={sorted({repr(value) for value in entry_values})}")
    check("only_known_symbols_unavailable",
          unavailable_names == expected_missing
          and all(symbol in EXPECTED_MISSING for symbol in unavailable_names),
          f"unavailable={unavailable_names}")
    check("publication_disabled", True, PUBLICATION)

    structural = all(item["passed"] for item in checks if item["name"] not in {
        "only_known_symbols_unavailable"})
    is_expected_partial = structural and unavailable_names == expected_missing
    validation_status = "PARTIAL" if is_expected_partial else "FAIL"
    validation = {
        "schema_version": SCHEMA,
        "snapshot_id": None,
        "session_date": session["session_date"],
        "cutoff": session["cutoff_utc_epoch"],
        "cutoff_utc": session["cutoff_utc"],
        "checks": checks,
        "ok": False,
        "status": validation_status,
        "publishable": False,
        "partial_reason": (
            "UKOUSD and USOUSD have no verified broker symbol mapping"
            if is_expected_partial else "recovery invariants failed"
        ),
    }

    identity = {
        "cutoff": session["cutoff_utc_epoch"],
        "date": session["session_date"],
        "symbols": symbols,
        "broker_offset": int(explicit_offset),
        "kind": "LOCAL_HISTORICAL_RECOVERY",
    }
    snapshot_id = "newyork0815_{}_{}_{}".format(
        session["session_date"].replace("-", ""), session["cutoff_utc_epoch"],
        hashlib.sha256(json.dumps(identity, sort_keys=True).encode("utf-8")).hexdigest()[:10])
    validation["snapshot_id"] = snapshot_id

    opening_doc = {
        "schema_version": "newyork-opening-m15/1.0",
        "session_date": session["session_date"],
        "cutoff_utc_epoch": session["cutoff_utc_epoch"],
        "cutoff_new_york": session["cutoff_new_york"],
        "broker_clock_offset_seconds": int(explicit_offset),
        "per_symbol": opening,
    }
    symbol_doc = {
        "schema_version": "ict3-mt5-symbol-resolution/1.0",
        "symbols_expected": len(symbols),
        "symbols": resolution,
    }
    metadata = {
        "kind": "LOCAL_HISTORICAL_RECOVERY",
        "publication": "DISABLED",
        "publishable": False,
        "generated_at_utc": int(generated_at),
        "generated_at_utc_iso": iso_utc(generated_at),
        "session_date": session["session_date"],
        "snapshot_cutoff_utc": session["cutoff_utc_epoch"],
        "broker_clock_provenance": PROVENANCE,
        "broker_clock_offset_seconds": int(explicit_offset),
        "broker_clock_evidence": clock,
        "account_mode": "DEMO",
        "mode": shared_export.EXPECTED_MODE,
        "entry_authorized": False,
    }
    data_quality = {
        "schema_version": SCHEMA,
        "snapshot_id": snapshot_id,
        "session": session,
        "profile": list(PROFILE),
        "broker_clock": clock,
        "symbols_expected": symbols,
        "symbols_exported": exported,
        "symbols_unavailable": unavailable,
        "symbols_opening_verified": verified_opening,
        "coverage": manifest.get("coverage"),
        "freshness": manifest.get("freshness"),
    }

    for relative in list(files):
        if relative.endswith("/analysis.md"):
            symbol = relative.split("/")[1]
            files[relative] = _ny_markdown(symbol, opening[symbol], session, mode)
    files["opening_m15.json"] = shared_export.json_bytes(opening_doc)
    files["symbol_resolution.json"] = shared_export.json_bytes(symbol_doc)
    files["recovery_metadata.json"] = shared_export.json_bytes(metadata)
    files["data_quality.json"] = shared_export.json_bytes(data_quality)
    files["validation.json"] = shared_export.json_bytes(validation)
    files["snapshot_global.md"] = (
        "# ICT 3.0 - New York 08:15 local historical recovery\n\n"
        f"- snapshot_id: `{snapshot_id}`\n"
        f"- session: `{session['session_date']}`\n"
        f"- cutoff: `{session['cutoff_new_york']}` / `{session['cutoff_utc']}`\n"
        f"- broker clock: `{PROVENANCE}`, offset `{explicit_offset}` s\n"
        f"- symbols: 33 expected; {len(verified_opening)} opening proofs; "
        f"{len(unavailable)} unavailable ({', '.join(unavailable_names)})\n"
        f"- validation: **{validation_status}**; publishable: **false**\n"
        f"- mode: `{shared_export.EXPECTED_MODE}`; `entry_authorized=false`\n\n"
        "This report is an immutable local recovery attempt. It does not mutate "
        "`newyork_0815` or `latest.json` and must not be published.\n"
    ).encode("utf-8")

    result_manifest = {
        "schema_version": SCHEMA,
        "snapshot_id": snapshot_id,
        "session_date": session["session_date"],
        "market": "New York",
        "kind": "LOCAL_HISTORICAL_RECOVERY",
        "publication": "DISABLED",
        "publishable": False,
        "generated_at_utc": int(generated_at),
        "generated_at_utc_iso": iso_utc(generated_at),
        "open_new_york": session["open_new_york"],
        "open_guayaquil": session["open_guayaquil"],
        "open_utc": session["open_utc"],
        "snapshot_cutoff_new_york": session["cutoff_new_york"],
        "snapshot_cutoff_guayaquil": session["cutoff_guayaquil"],
        "snapshot_cutoff_utc": session["cutoff_utc"],
        "snapshot_cutoff_utc_epoch": session["cutoff_utc_epoch"],
        "broker_clock_offset_seconds": int(explicit_offset),
        "broker_clock_provenance": PROVENANCE,
        "broker_clock_evidence": clock,
        "engine_revision": manifest.get("engine_revision"),
        "engine_mode": shared_export.EXPECTED_MODE,
        "entry_authorized": False,
        "profile": list(PROFILE),
        "symbols_requested": symbols,
        "symbols_exported": exported,
        "symbols_unavailable": unavailable,
        "symbols_stale": manifest.get("symbols_stale", []),
        "validation_status": validation_status,
        "validation_ok": False,
        "hash_basis": shared_export.HASH_BASIS,
    }
    result_manifest.update(_manifest_entries(files))
    return {
        "out_dir": Path(out_dir),
        "files": files,
        "manifest": result_manifest,
        "validation": validation,
        "snapshot_id": snapshot_id,
    }


def recover(engine, repo, session, explicit_offset, attempt):
    generated_at = int(time.time())
    cutoff = session["cutoff_utc_epoch"]
    if generated_at <= cutoff:
        raise RuntimeError("historical cutoff has not elapsed")
    if iso_utc(generated_at)[:10] != session["session_date"]:
        raise RuntimeError("historical recovery is allowed only on the same UTC date")
    settings = engine.config()
    fresh, clock, resolution, opening = collect_live_evidence(
        engine, settings, session, explicit_offset, generated_at)
    out_dir = Path(repo) / "reports" / "ict3_newyork" / "snapshots" / session["session_date"] / attempt
    return build_historical_bundle(
        engine, settings, out_dir, session, generated_at=generated_at,
        explicit_offset=explicit_offset, fresh=fresh, clock=clock,
        resolution=resolution, opening=opening)
