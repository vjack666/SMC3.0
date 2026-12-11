"""Canonical producer and consumer tests with synthetic engine and remote bytes."""
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_london as exporter
import publish_london as publisher
import run_daily
import session_certification as cert
import freshness
from session_schedule import SESSIONS

DAY = date(2026, 12, 8)
OFFSET = 7200
MAIN = "a" * 40
SNAPSHOT = "b" * 40


def test_resolved_broker_aliases_are_allowed_only_for_their_canonical_symbol():
    for canonical, broker in (("GER30", "DE40"), ("NDX100", "USTEC"), ("SPX500", "US500")):
        row = {"status": "RESOLVED", "canonical_symbol": canonical,
               "provider": cert.MT5, "provider_instrument": canonical,
               "broker_symbol": broker}
        assert cert._broker_mapping_valid(canonical, row)
        assert not cert._broker_mapping_valid(canonical, {**row, "broker_symbol": "OTHER"})
    assert not cert._broker_mapping_valid("EURUSD", {
        "status": "RESOLVED", "canonical_symbol": "EURUSD", "provider": cert.MT5,
        "provider_instrument": "EURUSD", "broker_symbol": "EURUSD.a",
    })


def test_broker_symbol_overrides_read_the_exact_resolution_artifact_key():
    evidence = {"symbol_resolution.json": {"symbols": {
        "GER30": {"status": "RESOLVED", "canonical_symbol": "GER30",
                  "provider": cert.MT5, "broker_symbol": "DE40"},
        "UKOUSD": {"status": "ROUTED", "canonical_symbol": "UKOUSD",
                   "provider": cert.DUKASCOPY, "broker_symbol": None},
        "EURUSD": {"status": "UNAVAILABLE", "canonical_symbol": "EURUSD",
                   "provider": cert.MT5, "broker_symbol": None},
    }}}
    assert run_daily.broker_symbol_overrides(evidence) == {"GER30": "DE40"}


def test_followup_clock_waits_for_a_distinct_system_second(monkeypatch):
    wall = iter((100.1, 100.7, 101.0))
    ticks = []
    monkeypatch.setattr(run_daily.time, "time", lambda: next(wall))
    monkeypatch.setattr(run_daily.time, "monotonic", lambda: 0.0)
    monkeypatch.setattr(run_daily.time, "sleep", lambda delay: ticks.append(delay))
    monkeypatch.setattr(run_daily.freshness, "measure_broker_clock",
                        lambda mt5, symbols: {"system_utc_epoch": 101, "symbols": symbols})
    assert run_daily._measure_followup_clock(object(), ["EURUSD"],
                                               {"system_utc_epoch": 100}) == {
        "system_utc_epoch": 101, "symbols": ["EURUSD"]}
    assert ticks


def test_collect_opening_uses_raw_utc_rates_even_when_diagnostic_offset_is_nonzero():
    window = SESSIONS["newyork_0815"]
    cutoff = int(window.cutoff(DAY).timestamp())
    expected = list(cert.opening_seconds(window, cutoff))

    class Rates:
        TIMEFRAME_M15 = 15

        def copy_rates_from_pos(self, symbol, timeframe, start, count):
            assert (symbol, timeframe, start) == ("EURUSD.pro", 15, 1)
            return [{"time": opened, "open": 1.1, "high": 1.2,
                     "low": 1.0, "close": 1.15} for opened in reversed(expected)]

    proof = cert.collect_opening(Rates(), "EURUSD.pro", window, cutoff,
                                 diagnostic_offset=7200, observed_at=cutoff + 2)
    assert proof["status"] == "VERIFIED"
    assert [row["open_utc_epoch"] for row in proof["bars"]] == expected


def test_utc_capture_identity_requires_matching_provider_api_and_revision(tmp_path):
    _, evidence, _ = _bundle(SESSIONS["london_0815"], tmp_path)
    capture = evidence["capture.json"]
    report = evidence["freshness_report.json"]
    provider_report = evidence["provider_report.json"]
    cutoff = report["cutoff_epoch"]
    assert cert._utc_capture_ok(capture, report, provider_report, cutoff, cutoff)

    mutations = (
        lambda: provider_report["providers"][cert.MT5].pop("api"),
        lambda: provider_report["providers"][cert.MT5].update(source_revision="different"),
        lambda: capture["source_identity"]["providers"][cert.MT5].update(
            timestamp_semantics="local broker time"),
        lambda: provider_report["providers"][cert.DUKASCOPY].pop("source_revision"),
        lambda: capture["source_identity"]["providers"][cert.DUKASCOPY].update(
            clock_offset_seconds=3600),
        lambda: provider_report["providers"][cert.DUKASCOPY].update(series=None),
        lambda: capture["source_identity"].pop("providers"),
    )
    for index, mutate in enumerate(mutations):
        snapshot = json.loads(json.dumps((capture, report, provider_report)))
        mutate()
        assert not cert._utc_capture_ok(capture, report, provider_report, cutoff, cutoff), index
        capture.clear(); capture.update(snapshot[0])
        report.clear(); report.update(snapshot[1])
        provider_report.clear(); provider_report.update(snapshot[2])


def test_clock_certificate_accepts_same_broker_tick_epoch_after_new_sample_second():
    first = {"system_utc_epoch": 100, "offset_seconds_raw": 7199,
             "offset_seconds": 7200, "broker_clock_epoch": 7299,
             "source": "max_last_tick_time", "override_applied": False,
             "symbols_used": 3}
    followup = {**first, "system_utc_epoch": 101, "offset_seconds_raw": 7198}
    assert cert._live_clock_ok({"broker_clock": first}, followup, 101, 7200)
    assert not cert._live_clock_ok({"broker_clock": first}, first, 101, 7200)


def test_dukascopy_engine_input_matches_native_bar_count(monkeypatch, tmp_path):
    captured = {}
    window = SESSIONS["newyork_0815"]
    cutoff = int(window.cutoff(DAY).timestamp())
    day_start = int(datetime.combine(DAY, datetime.min.time(), timezone.utc).timestamp())
    opened_by_frame = {}

    def capture_series(*args, **kwargs):
        frame = args[2]
        period = run_daily.duka.FRAMES[frame][1]
        latest_open = day_start - period if frame == "D1" else cutoff // period * period
        opened = tuple((latest_open - (99 - index) * period, 1.0, 2.0, 0.5, 1.5,
                        latest_open - (99 - index) * period + period <= cutoff)
                       for index in range(100))
        opened_by_frame[frame] = opened
        empty_d1 = frame == "D1"
        proof = {
            "price_digits": 2,
            "live_files": [{"utc_date": DAY.isoformat(),
                            "opened_bars": 0 if empty_d1 else 1,
                            "latest_open_epoch": None if empty_d1 else latest_open}],
        }
        return SimpleNamespace(opened=opened), proof

    def analyze_bars(symbol, frame, source, at):
        captured[frame] = source[2][frame]
        return {"latest_closed": at, "last_closed_by_tf": {frame: at}}

    monkeypatch.setattr(run_daily.duka, "capture_series", capture_series)
    engine = SimpleNamespace(BAR_COUNT=40, module=SimpleNamespace(analyze_bars=analyze_bars))
    _, evidence, merged = run_daily._dukascope_snapshot(
        engine, "UKOUSD", window, DAY, cutoff, tmp_path, tmp_path)

    assert set(captured) == set(exporter.PROFILE)
    assert all(len(rows) == 41 and rows[0][0] == opened_by_frame[frame][
               -40 if frame == "D1" else -41][0]
               and rows[-1][0] == (day_start if frame == "D1"
                                   else opened_by_frame[frame][-1][0])
               for frame, rows in captured.items())
    assert all(frame in evidence and frame in merged for frame in exporter.PROFILE)


def _clock(now):
    return {
        "source": "max_last_tick_time", "offset_seconds": OFFSET, "snap_seconds": 3600,
        "override_applied": False,
        "system_utc_epoch": now, "broker_clock_epoch": now + OFFSET - 1,
        "offset_seconds_raw": OFFSET - 1, "symbols_used": len(cert.MT5_SYMBOLS),
    }


def _bundle(window, tmp_path, symbols=None, kind=cert.LIVE):
    # Unit fixtures simulate both provider routes with explicit traceable inputs.
    all_symbols = tuple(cert.CATALOG_SYMBOLS)
    symbols = all_symbols if symbols is None else symbols
    allocation = cert.ROUTES
    cutoff = int(window.cutoff(DAY).timestamp())
    captured = int(window.capture_at(DAY).timestamp())
    stop = cutoff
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
            "timestamp_semantics": freshness.UTC_TIMESTAMP_SEMANTICS,
            "source_identity": {"providers": {}},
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
                cert.MT5: {"provider": cert.MT5, "api": cert.MT5_RATES_API,
                           "source_revision": cert.MT5_RATES_SOURCE_REVISION,
                           "server": "MetaQuotes-Demo", "symbols": sorted(
                               symbol for symbol in symbols if allocation[symbol].provider == cert.MT5),
                           "status": "MEASURED", "clock": _clock(captured),
                           "clock_followup": _clock(captured + 2),
                           "bar_time_basis": "UTC_VERIFIED",
                           "timestamp_semantics": freshness.UTC_TIMESTAMP_SEMANTICS,
                           "clock_offset_applied_to_bars_seconds": 0},
                cert.DUKASCOPY: {"provider": cert.DUKASCOPY,
                                 "api": cert.DUKASCOPY_SESSION_API,
                                 "status": "VERIFIED", "time_basis": "UTC_VERIFIED",
                                 "symbols": sorted(cert.DUKASCOPY_SYMBOLS),
                                 "clock_offset_seconds": 0,
                                 "timestamp_semantics": "UTC",
                                 "series": {symbol: {frame: {
                                     "archive_manifest_sha256": "d" * 64,
                                     "archive_chunks": [{"path": f"2025/{month:02d}/Dukascopy/oil.csv",
                                                         "sha256": "e" * 64, "bytes": 100, "rows": 10}
                                                        for month in range(1, 25)],
                                     "live_files": [{"utc_date": str(DAY),
                                                     "path": f"data/ict3_provider_captures/{symbol}_{frame}.csv",
                                                     "sha256": "f" * 64, "bytes": 100,
                                                     "fetched_at_utc": window.capture_at(DAY).isoformat(),
                                                     "opened_bars": 100, "closed_bars": 99,
                                                     "latest_open_epoch": (
                                                         int(window.cutoff(DAY).timestamp())
                                                         // cert.FRAME_SECONDS[frame]
                                                         * cert.FRAME_SECONDS[frame])}],
                                 } for frame in cert.PROFILE} for symbol in cert.DUKASCOPY_SYMBOLS}},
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
            "cutoff_epoch": cutoff, "engine_cutoff_epoch": stop, "clock_interpretation": "raw",
            "time_basis": "UTC_VERIFIED", "timestamp_semantics": freshness.UTC_TIMESTAMP_SEMANTICS,
            "broker_clock": _clock(captured), "broker_clock_offset_seconds": 0,
            "timeframes": list(exporter.PROFILE), "results": {
                symbol: {frame: {
                    "freshness_status": "FRESH",
                    "last_bar_open_epoch": (cutoff - 900 if frame == "M15"
                                             else cutoff - cert.FRAME_SECONDS[frame] * 3 // 2),
                    "last_bar_close_epoch": (cutoff if frame == "M15"
                                              else cutoff - cert.FRAME_SECONDS[frame] // 2),
                    "cutoff_epoch": cutoff, "reasons": [],
                } for frame in exporter.PROFILE} for symbol in symbols
            },
        },
    }
    duka_series = evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["series"]
    duka_revision = {
        symbol: {frame: {"archive_manifest_sha256": proof["archive_manifest_sha256"],
                         "raw_sha256": sorted(item["sha256"] for item in proof["live_files"])}
                 for frame, proof in frames.items()}
        for symbol, frames in duka_series.items()
    }
    evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["source_revision"] = duka_revision
    evidence["capture.json"]["source_identity"]["providers"] = {
        cert.MT5: {"provider": cert.MT5, "api": cert.MT5_RATES_API,
                   "source_revision": cert.MT5_RATES_SOURCE_REVISION,
                   "server": "MetaQuotes-Demo", "time_basis": "UTC_VERIFIED",
                   "timestamp_semantics": freshness.UTC_TIMESTAMP_SEMANTICS,
                   "clock_offset_applied_to_bars_seconds": 0,
                   "symbols": sorted(symbol for symbol in symbols
                                     if allocation[symbol].provider == cert.MT5)},
        cert.DUKASCOPY: {"provider": cert.DUKASCOPY,
                         "api": cert.DUKASCOPY_SESSION_API,
                         "source_revision": duka_revision,
                         "time_basis": "UTC_VERIFIED", "timestamp_semantics": "UTC",
                         "clock_offset_seconds": 0,
                         "symbols": sorted(cert.DUKASCOPY_SYMBOLS)},
    }
    bundle = exporter.build_bundle(
        synthetic, cutoff=cutoff, london_date=str(DAY), out_dir=tmp_path,
        symbols=symbols, broker_offset=0, window=window,
        provider_routes={symbol: {
            "provider": allocation[symbol].provider,
            "provider_instrument": allocation[symbol].provider_instrument,
            "clock_offset_seconds": 0,
            "status": "ROUTED" if allocation[symbol].provider == cert.MT5 else "VERIFIED",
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


def test_live_runner_certifies_and_verifies_exact_ohlc_artifact_bytes(tmp_path, monkeypatch):
    window = SESSIONS["london_0815"]
    _, evidence, engine = _bundle(window, tmp_path)
    chart = engine.ict_chart

    def capture_profile(settings, symbol, cutoff):
        route = cert.ROUTES[symbol]
        analyses = {frame: chart(settings, symbol, frame, cutoff) for frame in exporter.PROFILE}
        candles = {}
        for frame, analysis in analyses.items():
            last = analysis["last_closed_by_tf"][frame]
            analysis["latest_closed"] = last
            interval = cert.FRAME_SECONDS[frame]
            candles[frame] = [
                {"opened": last - interval * (4 - index), "closed": last - interval * (3 - index),
                 "open": 1.234, "high": 1.235, "low": 1.23, "close": 1.2345}
                for index in range(4)
            ]
        return {
            "capture_id": hashlib.sha256(symbol.encode()).hexdigest()[:32],
            "canonical_instrument": symbol, "provider": route.provider,
            "provider_instrument": route.provider_instrument, "source_revision": "fixture-source",
            "engine_revision": engine.REVISION, "engine_cutoff": cutoff, "time_basis": "UTC_VERIFIED",
            "clock_evidence": {"verified": True, "timestamp_semantics": "UTC"},
            "digits": 5, "tick_size": 0.00001, "candles": candles, "analyses": analyses,
        }

    engine.capture_profile = capture_profile
    cutoff = int(window.cutoff(DAY).timestamp())
    evidence["_external_results"] = {}
    for symbol in cert.DUKASCOPY_SYMBOLS:
        capture = capture_profile({}, symbol, cutoff)
        evidence["_external_results"][symbol] = {"capture": capture, "analyses": capture["analyses"]}
    for path in ("validation.json", "data_quality.json"):
        evidence.pop(path)

    monkeypatch.setattr(exporter, "load_engine", lambda root: engine)
    monkeypatch.setattr(run_daily, "capture_evidence", lambda *args, **kwargs: (0, evidence))

    def verify_staged_snapshot(repo, session, day):
        folder = cert.folder_for(session, day)
        manifest = json.loads((repo / folder / "manifest.json").read_bytes())
        assert manifest["schema_version"] == exporter.SESSION_CAPTURE_SCHEMA_VERSION
        entries = {entry["path"]: entry for entry in manifest["files"]}
        assert "coverage.json" in entries
        assert len(entries) == 8 + len(cert.CATALOG_SYMBOLS) * 17 + 1
        expected_artifacts = ("instruments/EURUSD/charts/M15.png", "instruments/UKOUSD/ohlc/M15.json.gz")
        for path in expected_artifacts:
            raw_bytes = (repo / folder / path).read_bytes()
            assert entries[path]["bytes"] == len(raw_bytes)
            assert entries[path]["sha256"] == hashlib.sha256(raw_bytes).hexdigest()

        def remote_bytes(path, sha):
            assert sha == SNAPSHOT
            return (repo / path).read_bytes()

        monkeypatch.setattr(publisher, "remote_bytes", remote_bytes)
        verified = publisher.verify_bundle(folder, SNAPSHOT)
        assert verified["ok"], verified
        result = cert.assess(session, day, verified["manifest"], verified["evidence"])
        assert result["eligible"], result

        capture_bytes = sum(entry["bytes"] for entry in entries.values()
                            if exporter.capture_artifact_path(entry["path"]))
        with monkeypatch.context() as low_limit:
            low_limit.setattr(exporter, "MAX_CAPTURE_ARTIFACT_BYTES", capture_bytes)
            blocked = cert.assess(session, day, verified["manifest"], verified["evidence"])
            assert not blocked["checks"]["complete_artifact_inventory"]
            with pytest.raises(ValueError, match="límite de bytes"):
                publisher.verify_bundle(folder, SNAPSHOT)

        png = expected_artifacts[0]

        def normalized_png(path, sha):
            data = remote_bytes(path, sha)
            return exporter.lf_normalize(data) if path == f"{folder}/{png}" else data

        monkeypatch.setattr(publisher, "remote_bytes", normalized_png)
        assert publisher.verify_bundle(folder, SNAPSHOT)["errors"] == [f"{folder}/{png}"]
        return {"ok": True}

    monkeypatch.setattr(publisher, "promote", verify_staged_snapshot)
    result = run_daily.run_session(tmp_path, window, now_override=window.capture_at(DAY))
    assert result["ok"], result


def test_empty_current_dukascopy_d1_uses_only_masked_utc_boundary(tmp_path):
    window = SESSIONS["newyork_0815"]
    bundle, evidence, _ = _bundle(window, tmp_path)
    marker_epoch = int(datetime.combine(DAY, datetime.min.time(), timezone.utc).timestamp())
    for symbol in cert.DUKASCOPY_SYMBOLS:
        proof = evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["series"][symbol]["D1"]
        proof["live_files"] = [{
            "utc_date": DAY.isoformat(),
            "path": f"data/ict3_provider_captures/{symbol}_D1_empty.csv",
            "sha256": hashlib.sha256(b"").hexdigest(), "bytes": 0,
            "fetched_at_utc": window.capture_at(DAY).isoformat(),
            "opened_bars": 0, "closed_bars": 0, "latest_open_epoch": None,
        }]
        proof["engine_tail_marker"] = {
            "open_epoch": marker_epoch,
            "prior_closed_open_epoch": marker_epoch - cert.FRAME_SECONDS["D1"],
            "source": "Dukascopy timeframe boundary",
            "ohlc_consumed": False,
        }
    duka = evidence["provider_report.json"]["providers"][cert.DUKASCOPY]
    for symbol in cert.DUKASCOPY_SYMBOLS:
        proof = duka["series"][symbol]["D1"]
        duka["source_revision"][symbol]["D1"]["raw_sha256"] = sorted(
            item["sha256"] for item in proof["live_files"] if item.get("sha256"))
    evidence["capture.json"]["source_identity"]["providers"][cert.DUKASCOPY][
        "source_revision"] = json.loads(json.dumps(duka["source_revision"]))
    assert cert.assess(window, DAY, bundle["manifest"], evidence)["eligible"]

    proof = evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["series"][
        cert.DUKASCOPY_SYMBOLS[0]]["D1"]
    proof["live_files"][0]["utc_date"] = "2026-12-09"
    assert not cert.assess(window, DAY, bundle["manifest"], evidence)["eligible"]


def test_certifier_checks_hashes_for_recent_archive_revisions(tmp_path):
    window = SESSIONS["newyork_0815"]
    bundle, evidence, _ = _bundle(window, tmp_path)
    opened = int(datetime.combine(DAY, datetime.min.time(), timezone.utc).timestamp()) + 4 * 3600
    for symbol in cert.DUKASCOPY_SYMBOLS:
        proof = evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["series"][symbol]["H4"]
        proof["archive_live_revisions"] = [{
            "open_epoch": opened,
            "archive_bar_sha256": "a" * 64,
            "live_bar_sha256": "b" * 64,
        }]
    assert cert.assess(window, DAY, bundle["manifest"], evidence)["eligible"]
    evidence["provider_report.json"]["providers"][cert.DUKASCOPY]["series"][
        cert.DUKASCOPY_SYMBOLS[0]]["H4"]["archive_live_revisions"][0]["live_bar_sha256"] = "invalid"
    assert not cert.assess(window, DAY, bundle["manifest"], evidence)["eligible"]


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
        evidence["provider_report.json"]["providers"][cert.MT5]["clock"]["system_utc_epoch"] -= 3600
    elif change == "static_clock":
        evidence["provider_report.json"]["providers"][cert.MT5]["clock_followup"] = (
            evidence["provider_report.json"]["providers"][cert.MT5]["clock"])
    elif change == "before_capture":
        evidence["capture.json"]["captured_at_epoch"] -= 1
    result = cert.assess(window, DAY, manifest, evidence)
    assert result["checks"]["structural_validation"] is True
    assert result["eligible"] is False


def test_live_utc_rates_do_not_require_broker_ticks(tmp_path):
    window = SESSIONS["london_0815"]
    bundle, evidence, _ = _bundle(window, tmp_path)
    for key in ("clock", "clock_followup"):
        clock = evidence["provider_report.json"]["providers"][cert.MT5][key]
        clock.update(source="unavailable", broker_clock_epoch=None,
                     offset_seconds_raw=0, offset_seconds=0, symbols_used=0)
    result = cert.assess(window, DAY, bundle["manifest"], evidence)
    assert result["checks"]["capture_clock_utc"] is True
    assert result["eligible"] is True


@pytest.mark.parametrize("recovery", (False, True))
def test_partial_or_recovery_runner_never_promotes(tmp_path, monkeypatch, recovery):
    window = SESSIONS["london_0830"]
    _, evidence, engine = _bundle(window, tmp_path, kind=cert.RECOVERY if recovery else cert.LIVE)
    evidence["opening_m15.json"]["symbols"].pop(cert.MT5_SYMBOLS[0])
    monkeypatch.setattr(run_daily, "utc_now", lambda: window.capture_at(DAY).astimezone(timezone.utc))
    loaded_roots = []
    monkeypatch.setattr(exporter, "load_engine",
                        lambda root: loaded_roots.append(Path(root).resolve()) or engine)
    monkeypatch.setattr(run_daily, "capture_evidence", lambda *args, **kwargs: (0, evidence))
    monkeypatch.setattr(publisher, "promote", lambda *args: pytest.fail("partial/recovery promoted"))
    selected_engine_root = tmp_path / "reviewed-engine"
    result = run_daily.run_session(tmp_path, window, engine_root=selected_engine_root,
                                   recovery=recovery)
    assert result["advance_gpt"] is False
    assert result["structural_validation"] == "PASS"
    # 31 MT5 routes less the injected missing opening = 30.
    assert result["symbols_verified"] == 30
    assert loaded_roots == [selected_engine_root.resolve()]
    assert not (tmp_path / cert.folder_for(window, DAY)).exists()
    assert not (tmp_path / window.latest_path).exists()
    assert (tmp_path / result["snapshot_path"] / "local_certification.json").is_file()


def test_existing_canonical_retry_promotes_exact_bundle_without_recapture(tmp_path, monkeypatch):
    window = SESSIONS["newyork_0815"]
    canonical = tmp_path / cert.folder_for(window, DAY)
    canonical.mkdir(parents=True)
    monkeypatch.setattr(exporter, "load_engine", lambda *_: pytest.fail("recaptured existing session"))
    monkeypatch.setattr(publisher, "promote", lambda repo, selected, day: {
        "advance_gpt": False, "path": cert.folder_for(selected, day),
    })
    result = run_daily.run_session(
        tmp_path, window, requested_day=DAY, now_override=window.capture_at(DAY))
    assert result == {"advance_gpt": False, "path": cert.folder_for(window, DAY)}
