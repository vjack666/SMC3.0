"""Canonical producer and consumer tests with synthetic engine and remote bytes."""
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_london as exporter
import publish_london as publisher
import run_daily
import session_certification as cert
from session_schedule import SESSIONS

DAY = date(2026, 12, 8)
OFFSET = 7200
MAIN = "a" * 40
SNAPSHOT = "b" * 40


def _clock(now):
    return {
        "source": "max_last_tick_time", "offset_seconds": OFFSET, "override_applied": False,
        "system_utc_epoch": now, "broker_clock_epoch": now + OFFSET - 1,
        "offset_seconds_raw": OFFSET - 1, "symbols_used": len(cert.MT5_SYMBOLS),
    }


def _bundle(window, tmp_path, symbols=None, kind=cert.LIVE):
    # Unit fixtures simulate both provider routes; production may not promote
    # until real Dukascopy OHLC evidence is supplied for the two oil symbols.
    all_symbols = tuple(cert.CATALOG_SYMBOLS)
    symbols = all_symbols if symbols is None else symbols
    allocation = cert.ROUTES
    cutoff = int(window.cutoff(DAY).timestamp())
    captured = int(window.capture_at(DAY).timestamp())
    stop = cutoff + OFFSET
    synthetic = exporter.synthetic_engine()
    base = synthetic.ict_chart
    synthetic.MT5_SYMBOLS = all_symbols

    def chart(settings, symbol, frame, cutoff):
        doc = base(settings, "EURUSD", frame, cutoff)
        doc["symbol"] = symbol
        return doc

    synthetic.ict_chart = chart
    evidence = {
        "capture.json": {
            "kind": kind, "captured_at_epoch": captured, "session": window.name,
            "session_date": str(DAY), "account_mode": "DEMO", "entry_authorized": False,
            "broker_clock_followup": _clock(captured + 2),
        },
        "symbol_resolution.json": {
            "symbols": {symbol: {
                "status": "RESOLVED" if allocation[symbol].provider == cert.MT5 else "VERIFIED",
                "canonical_symbol": symbol,
                "provider": allocation[symbol].provider,
                "provider_instrument": allocation[symbol].provider_instrument,
                "broker_symbol": symbol if allocation[symbol].provider == cert.MT5 else None,
            } for symbol in symbols},
        },
        "provider_report.json": {
            "providers": {
                cert.MT5: {"status": "MEASURED", "clock": {"source": "max_last_tick_time"}},
                cert.DUKASCOPY: {"status": "VERIFIED", "clock_offset_seconds": 0,
                                 "timestamp_semantics": "UTC"},
            },
            "symbols": {symbol: {
                "provider": allocation[symbol].provider,
                "provider_instrument": allocation[symbol].provider_instrument,
                "status": "MEASURED" if allocation[symbol].provider == cert.MT5 else "VERIFIED",
            } for symbol in symbols},
        },
        "opening_m15.json": {
            "session": window.name, "session_date": str(DAY), "cutoff_epoch": cutoff,
            "symbols": {
                symbol: {"status": "VERIFIED", "bars": [
                    {"finalized": True, "open_utc_epoch": opened, "close_utc_epoch": opened + 900,
                     "open": 99, "high": 103, "low": 98, "close": 100}
                    for opened in cert.opening_seconds(window, cutoff)
                ]} for symbol in symbols
            },
        },
        "freshness_report.json": {
            "cutoff_epoch": cutoff, "engine_cutoff_epoch": stop, "clock_interpretation": "compensate",
            "broker_clock": _clock(captured), "broker_clock_offset_seconds": OFFSET,
            "timeframes": list(exporter.PROFILE), "results": {
                symbol: {
                    **{frame: {} for frame in exporter.PROFILE if frame != "M15"},
                    "M15": {"freshness_status": "FRESH", "last_bar_open_epoch": cutoff - 900,
                            "last_bar_close_epoch": cutoff},
                } for symbol in symbols
            },
        },
    }
    bundle = exporter.build_bundle(
        synthetic, cutoff=cutoff, london_date=str(DAY), out_dir=tmp_path,
        symbols=symbols, broker_offset=OFFSET, window=window,
        provider_routes={symbol: {
            "provider": allocation[symbol].provider,
            "provider_instrument": allocation[symbol].provider_instrument,
            "clock_offset_seconds": OFFSET if allocation[symbol].provider == cert.MT5 else 0,
            "status": "ROUTED",
        } for symbol in symbols},
        external_results={symbol: {
            frame: synthetic.ict_chart({}, symbol, frame, cutoff)
            for frame in exporter.PROFILE
        } for symbol in symbols if allocation[symbol].provider == cert.DUKASCOPY},
        extra_files={path: exporter.json_bytes(doc) for path, doc in evidence.items()},
    )
    evidence.update({path: json.loads(bundle["files"][path])
                     for path in ("validation.json", "data_quality.json")})
    return bundle, evidence, synthetic


def _remote(window, bundle):
    folder = cert.folder_for(window, DAY)
    manifest = bundle["manifest"]
    encoded = exporter.json_bytes(manifest)
    files = {(f"{folder}/{path}", SNAPSHOT): raw for path, raw in bundle["files"].items()}
    files.update({(f"{folder}/manifest.json", sha): encoded for sha in (MAIN, SNAPSHOT)})
    latest = {
        "status": cert.CERTIFIED, "advance_gpt": True, "session": window.name,
        "session_date": str(DAY), "snapshot_id": manifest["snapshot_id"],
        "snapshot_cutoff_utc": manifest["snapshot_cutoff_utc"], "path": folder,
        "manifest": f"{folder}/manifest.json", "manifest_sha256": hashlib.sha256(encoded).hexdigest(),
        "verified_commit": SNAPSHOT, "files_verified": manifest["file_count"],
        "symbols_verified": cert.CATALOG_SIZE, "verified_at_utc": window.capture_at(DAY).isoformat(),
        "engine_mode": exporter.EXPECTED_MODE, "entry_authorized": False,
    }
    return files, latest


@pytest.mark.parametrize("window", SESSIONS.values(), ids=SESSIONS.keys())
def test_exact_session_is_certified_only_with_verified_remote_artifacts(window, tmp_path, monkeypatch):
    bundle, evidence, _ = _bundle(window, tmp_path)
    assert cert.assess(window, DAY, bundle["manifest"], evidence)["eligible"]
    files, latest = _remote(window, bundle)
    files[window.latest_path, MAIN] = exporter.json_bytes(latest)
    monkeypatch.setattr(publisher, "remote_bytes", lambda path, sha: files[path, sha])
    result = publisher.certify_latest(window, DAY, main_sha=MAIN)
    assert result["advance_gpt"] is True, result
    files[latest["manifest"], MAIN] += b" "
    assert publisher.certify_latest(window, DAY, main_sha=MAIN)["advance_gpt"] is False


@pytest.mark.parametrize("change", ("stale_date", "old_status", "wrong_session", "recovery_path",
                                    "late_verify", "tamper", "same_hash_list_duplicate"))
def test_reader_blocks_ineligible_pointers_and_remote_bytes(change, tmp_path, monkeypatch):
    window = SESSIONS["newyork_0815"]
    bundle, _, _ = _bundle(window, tmp_path)
    files, latest = _remote(window, bundle)
    if change == "stale_date":
        latest["session_date"] = "2026-12-07"
    elif change == "old_status":
        latest["status"] = "VALIDATED"
    elif change == "wrong_session":
        latest["session"] = "london_0815"
    elif change == "recovery_path":
        latest["path"] += "_local_recovery"
    elif change == "late_verify":
        latest["verified_at_utc"] = window.read_at(DAY).isoformat()
    elif change == "tamper":
        files[f"{latest['path']}/snapshot_global.md", SNAPSHOT] += b"tampered"
    else:
        manifest = bundle["manifest"]
        manifest["files"][-1] = manifest["files"][0]
        encoded = exporter.json_bytes(manifest)
        latest["manifest_sha256"] = hashlib.sha256(encoded).hexdigest()
        files[latest["manifest"], MAIN] = files[latest["manifest"], SNAPSHOT] = encoded
    files[window.latest_path, MAIN] = exporter.json_bytes(latest)
    monkeypatch.setattr(publisher, "remote_bytes", lambda path, sha: files[path, sha])
    assert publisher.certify_latest(window, DAY, main_sha=MAIN)["advance_gpt"] is False


@pytest.mark.parametrize("change", ("missing", "duplicate", "stale", "zero_position", "recovery",
                                    "bad_clock", "static_clock", "before_capture"))
def test_structural_pass_does_not_allow_canonical_promotion(change, tmp_path):
    window = SESSIONS["london_0815"]
    subset = cert.MT5_SYMBOLS[:-2] if change == "missing" else None
    bundle, evidence, _ = _bundle(window, tmp_path, subset)
    manifest = bundle["manifest"]
    symbol = cert.MT5_SYMBOLS[0]
    if change == "duplicate":
        manifest["symbols_exported"][-1] = symbol
    elif change == "stale":
        evidence["freshness_report.json"]["results"][symbol]["M15"]["last_bar_close_epoch"] -= 900
    elif change == "zero_position":
        evidence["opening_m15.json"]["symbols"][symbol]["bars"][0]["finalized"] = False
    elif change == "recovery":
        evidence["capture.json"]["kind"] = cert.RECOVERY
    elif change == "bad_clock":
        evidence["freshness_report.json"]["broker_clock"]["broker_clock_epoch"] += 3600
    elif change == "static_clock":
        evidence["capture.json"]["broker_clock_followup"] = evidence["freshness_report.json"]["broker_clock"]
    elif change == "before_capture":
        evidence["capture.json"]["captured_at_epoch"] -= 1
    result = cert.assess(window, DAY, manifest, evidence)
    assert result["checks"]["structural_validation"] is True
    assert result["eligible"] is False


@pytest.mark.parametrize("recovery", (False, True))
def test_partial_or_recovery_runner_never_promotes(tmp_path, monkeypatch, recovery):
    window = SESSIONS["london_0830"]
    _, evidence, engine = _bundle(window, tmp_path, kind=cert.RECOVERY if recovery else cert.LIVE)
    evidence["opening_m15.json"]["symbols"].pop(cert.MT5_SYMBOLS[0])
    monkeypatch.setattr(run_daily, "utc_now", lambda: window.capture_at(DAY).astimezone(timezone.utc))
    monkeypatch.setattr(exporter, "load_engine", lambda root: engine)
    monkeypatch.setattr(run_daily, "capture_evidence", lambda *args, **kwargs: (OFFSET, evidence))
    monkeypatch.setattr(publisher, "promote", lambda *args: pytest.fail("partial/recovery promoted"))
    result = run_daily.run_session(tmp_path, window, recovery=recovery)
    assert result["advance_gpt"] is False
    assert result["structural_validation"] == "PASS"
    # The live adapter is intentionally fail-closed until current Dukascopy
    # evidence is supplied; 31 MT5 routes less the injected missing opening = 30.
    assert result["symbols_verified"] == 30
    assert not (tmp_path / cert.folder_for(window, DAY)).exists()
    assert not (tmp_path / window.latest_path).exists()
    assert (tmp_path / result["snapshot_path"] / "local_certification.json").is_file()
