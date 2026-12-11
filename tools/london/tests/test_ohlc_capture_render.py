from __future__ import annotations

import pytest
import gzip
import hashlib
import json
import copy
import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import ict
import pandas as pd
from tools.london import chart_renderer
from tools.london.export_london import (PROFILE, TF_SECONDS, build_bundle,
                                        build_analysis, build_chart_objects,
                                        expected_cutoff, md_instrument, synthetic_engine)


def _capture(time_basis="MT5_ENCODED_CLOCK_UNVERIFIED_UTC"):
    candles = {}
    analyses = {}
    for frame in PROFILE:
        base = 1_000_000
        interval = TF_SECONDS[frame]
        candles[frame] = [{"opened": base + i * interval, "closed": base + (i + 1) * interval,
                           "open": 1.1 + i / 10000, "high": 1.101 + i / 10000,
                           "low": 1.099 + i / 10000, "close": 1.1005 + i / 10000}
                          for i in range(12)]
        analyses[frame] = {"latest_closed": candles[frame][-1]["closed"]}
    return {"capture_id": "fixture-capture-001", "candles": candles,
            "analyses": analyses, "digits": 5, "tick_size": 0.00001,
            "engine_cutoff": 1_000_000 + 12 * TF_SECONDS["D1"], "time_basis": time_basis,
            "source_revision": "fixture-engine"}


def test_render_emits_four_deterministic_pngs_with_source_metadata():
    capture = _capture()
    pngs_a, spec_a = chart_renderer.render_capture(
        capture, symbol="EURUSD", provider="FIXTURE", capture_id=capture["capture_id"],
        revision="fixture-engine", cutoff=capture["engine_cutoff"])
    pngs_b, spec_b = chart_renderer.render_capture(
        capture, symbol="EURUSD", provider="FIXTURE", capture_id=capture["capture_id"],
        revision="fixture-engine", cutoff=capture["engine_cutoff"])
    assert set(pngs_a) == set(PROFILE)
    assert pngs_a == pngs_b
    assert spec_a == spec_b
    assert all(data.startswith(b"\x89PNG\r\n\x1a\n") for data in pngs_a.values())
    assert all(spec_a["charts"][tf]["bar_count"] == 12 for tf in PROFILE)
    assert all(spec_a["charts"][tf]["time_basis"] == capture["time_basis"] for tf in PROFILE)
    assert all(len(spec_a["charts"][tf]["visible_labels"]) == 4 for tf in PROFILE)
    for tf, png in pngs_a.items():
        labels = spec_a["charts"][tf]["visible_labels"]
        assert labels[0]["text"] == f"EURUSD | {tf} | FIXTURE"
        assert labels[1]["text"].startswith("UTC ") and labels[2]["text"].startswith("GYE ")
        assert labels[3]["text"] == "NO CERTIFICADO | GAPS PENDIENTES 0 | CALENDARIO PENDIENTE"
        assert spec_a["charts"][tf]["certification_status"] == "NO CERTIFICADO"
        assert spec_a["charts"][tf]["calendar_gap_classification"] == "PENDING_VERSIONED_PROVIDER_CALENDAR"
        assert all(0 <= label["x"] < 1200 and 0 <= label["y"] < 102 for label in labels)
        # Confirm the title is rasterized into the image banner, not only PNG tEXt.
        pos, idat = 8, []
        while pos < len(png):
            size = struct.unpack(">I", png[pos:pos + 4])[0]
            kind = png[pos + 4:pos + 8]
            payload = png[pos + 8:pos + 8 + size]
            if kind == b"IDAT":
                idat.append(payload)
            pos += size + 12
        raw = zlib.decompress(b"".join(idat))
        banner_pixels = raw[:102 * (1 + 1200 * 3)]
        assert any(b != 255 for b in banner_pixels)


def test_future_or_wrong_profile_capture_is_rejected():
    capture = _capture()
    capture["candles"]["M15"][-1]["closed"] = capture["engine_cutoff"] + 1
    with pytest.raises(ValueError, match="BAR_CAUSAL_INVALID"):
        chart_renderer.render_capture(capture, symbol="EURUSD", provider="FIXTURE",
                                      capture_id=capture["capture_id"], revision="r",
                                      cutoff=capture["engine_cutoff"])
    capture = _capture()
    del capture["candles"]["M15"]
    with pytest.raises(ValueError, match="CAPTURE_PROFILE"):
        chart_renderer.render_capture(capture, symbol="EURUSD", provider="FIXTURE",
                                      capture_id=capture["capture_id"], revision="r", cutoff=2_000_000)


def test_verified_utc_clock_requires_explicit_evidence():
    capture = _capture("UTC_VERIFIED")
    kwargs = dict(symbol="EURUSD", provider="FIXTURE", capture_id=capture["capture_id"],
                  revision="r", cutoff=capture["engine_cutoff"])
    with pytest.raises(ValueError, match="CLOCK_EVIDENCE_REQUIRED"):
        chart_renderer.render_capture(capture, **kwargs)
    pngs, spec = chart_renderer.render_capture(capture, **kwargs,
                                               clock_evidence={"verified": True, "basis": "fixture"})
    assert len(pngs) == 4
    assert spec["clock_evidence"]["verified"] is True


def test_engine_capture_reads_source_once_and_hashes_exact_closed_frames(monkeypatch):
    calls = []
    base = 1_700_000_000
    bars = {tf: tuple((base + i * ict.SECONDS[tf], 1.1, 1.2, 1.0, 1.15)
                      for i in range(3)) for tf in PROFILE}
    source = (5, 0.00001, bars, ())

    def read_bars(settings, symbol, frames):
        calls.append((settings, symbol, tuple(frames)))
        return source

    def analyze(symbol, frame, passed_source, cutoff):
        assert passed_source[2] is bars
        closed = ict.closed_frame(passed_source[2][frame], frame, cutoff)
        return {"latest_closed": int(closed["closed"].iloc[-1])}

    monkeypatch.setattr(ict, "read_bars", read_bars)
    monkeypatch.setattr(ict, "analyze_bars", analyze)
    settings = {"read_only": True, "server": "Broker-A",
                "ict3_broker_symbols": {"EURUSD": "EURUSD.x"},
                "ict3_application_revision": "app-rev-a"}
    capture = ict.capture_profile(settings, "EURUSD", base + ict.SECONDS["D1"] * 10)

    assert len(calls) == 1
    assert set(capture["candles"]) == set(PROFILE)
    assert set(capture["analyses"]) == set(PROFILE)
    assert all(capture["analyses"][tf]["latest_closed"] == capture["candles"][tf][-1]["closed"]
               for tf in PROFILE)
    assert len(capture["capture_id"]) == 32
    assert capture["time_basis"] == "UTC_VERIFIED"
    assert capture["clock_evidence"]["api"] == "copy_rates_from_pos"
    assert capture["provider_server"] == "Broker-A" and capture["provider_instrument"] == "EURUSD.x"
    assert capture["source_revision"] == "MetaTrader5.copy_rates_from_pos"
    assert capture["engine_revision"] == ict.REVISION
    assert "login" not in capture
    server_variant = ict.capture_profile({**settings, "server": "Broker-B"}, "EURUSD",
                                         base + ict.SECONDS["D1"] * 10)
    assert server_variant["capture_id"] != capture["capture_id"]
    monkeypatch.setattr(ict, "read_bars", lambda *_: (5, 0.00002, bars, ()))
    tick_variant = ict.capture_profile(settings, "EURUSD", base + ict.SECONDS["D1"] * 10)
    assert tick_variant["capture_id"] != capture["capture_id"]
    monkeypatch.setattr(ict, "read_bars", lambda *_: (3, 0.00001, bars, ()))
    digits_variant = ict.capture_profile(settings, "EURUSD", base + ict.SECONDS["D1"] * 10)
    assert digits_variant["capture_id"] != capture["capture_id"]
    primary = {**capture["analyses"]["M15"], "symbol": "EURUSD", "frame": "M15",
               "asof": capture["engine_cutoff"],
               "last_closed_by_tf": {tf: capture["analyses"][tf]["latest_closed"] for tf in PROFILE}}
    analysis = build_analysis(primary, capture["analyses"], capture["engine_cutoff"],
                              broker_offset=7200, provider="MetaTrader5", capture=capture)
    assert analysis["provider"] == "MetaTrader5"
    assert analysis["time_basis"] == "UTC"
    assert analysis["broker_clock_offset_seconds"] == 0
    assert analysis["asof_real_utc"] == pd.Timestamp(capture["engine_cutoff"], unit="s", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    markdown = md_instrument("EURUSD", primary, {"count": 0}, {"levels": []},
                             {"count": 0, "events": []}, {"counts": {}},
                             broker_offset=7200, provider="MetaTrader5", capture=capture)
    assert "provider: `MetaTrader5`" in markdown and "time basis: `UTC`" in markdown
    assert "MT5 encoded-clock" not in markdown and "offset applied: `0` s" in markdown
    legacy = build_analysis(primary, capture["analyses"], capture["engine_cutoff"], broker_offset=7200)
    assert legacy["broker_clock_offset_seconds"] == 7200
    assert "MT5 encoded-clock" in legacy["time_basis_note"]


def test_real_exporter_entrypoint_writes_one_capture_four_sidecars_and_four_charts(tmp_path):
    engine = synthetic_engine()
    cutoff = expected_cutoff("2026-11-23")
    original = engine.ict_chart
    calls = []

    def capture_profile(settings, symbol, engine_cutoff):
        calls.append((symbol, engine_cutoff))
        analyses = {tf: original(settings, symbol, tf, engine_cutoff) for tf in PROFILE}
        candles = {}
        for tf in PROFILE:
            last = analyses[tf]["last_closed_by_tf"][tf]
            analyses[tf]["latest_closed"] = last
            interval = TF_SECONDS[tf]
            candles[tf] = [{"opened": last - interval * (4 - i), "closed": last - interval * (3 - i),
                            "open": 1.1, "high": 1.101, "low": 1.099, "close": 1.1005}
                           for i in range(4)]
        return {"capture_id": "a" * 32, "analyses": analyses, "candles": candles,
                "digits": 5, "tick_size": 0.00001, "engine_cutoff": engine_cutoff,
                "time_basis": "SYNTHETIC_FIXTURE", "source_revision": "synthetic-revision",
                "provider": "SYNTHETIC_FIXTURE", "canonical_instrument": symbol,
                "provider_instrument": symbol, "clock_evidence": None}

    def forbidden_requery(*args, **kwargs):
        raise AssertionError("exporter attempted a second per-frame read")

    engine.capture_profile = capture_profile
    engine.ict_chart = forbidden_requery
    bundle = build_bundle(engine, cutoff=cutoff, london_date="2026-11-23",
                          out_dir=tmp_path / "bundle", symbols=["EURUSD"],
                          provider="SYNTHETIC_FIXTURE")
    files = bundle["files"]
    root = "instruments/EURUSD/"
    assert calls == [("EURUSD", cutoff)]
    assert all(root + "ohlc/" + tf + ".json.gz" in files for tf in PROFILE)
    assert all(root + "charts/" + tf + ".png" in files for tf in PROFILE)
    assert root + "capture.json" in files
    assert root + "render_spec.json" in files
    assert bundle["manifest"]["validation_ok"] is True
    legacy_report = files[root + "analysis.md"].decode("utf-8")
    assert "MT5 encoded-clock" in legacy_report


def _dukascopy_fixture(cutoff):
    engine = synthetic_engine()
    analyses = {tf: engine.ict_chart({}, "UKOUSD", tf, cutoff) for tf in PROFILE}
    candles = {}
    for tf in PROFILE:
        last = analyses[tf]["last_closed_by_tf"][tf]
        analyses[tf]["latest_closed"] = last
        interval = TF_SECONDS[tf]
        candles[tf] = [{"opened": last - interval * (4 - i), "closed": last - interval * (3 - i),
                        "open": 75.0, "high": 75.4, "low": 74.8, "close": 75.2}
                       for i in range(4)]
    capture = {
        "capture_id": hashlib.sha256(b"dukascopy-brent-utc-fixture").hexdigest()[:32],
        "canonical_instrument": "UKOUSD", "provider": "Dukascopy",
        "provider_instrument": "Brent", "source_revision": "FIXTURE-SOURCE-SHA256",
        "engine_revision": "ICT2-FIXTURE-REVISION", "engine_cutoff": cutoff,
        "time_basis": "UTC_VERIFIED",
        "clock_evidence": {"verified": True, "timestamp_semantics": "UTC",
                           "source": "fixture-only; no real-data claim"},
        "digits": 2, "tick_size": 0.01, "candles": candles,
        "auxiliary_inputs": {"fixture_note": "Synthetic fixture; no downloaded/archive data."},
    }
    return {"analyses": analyses, "capture": capture}


def test_exporter_accepts_dukascope_contract_without_mt5_fallback(tmp_path):
    engine = synthetic_engine()
    engine.ict_chart = lambda *a, **k: (_ for _ in ()).throw(AssertionError("MT5 fallback called"))
    cutoff = expected_cutoff("2026-11-23")
    external = _dukascopy_fixture(cutoff)
    routes = {"UKOUSD": {"provider": "Dukascopy", "provider_instrument": "Brent",
                         "clock_offset_seconds": 7_200}}
    bundle = build_bundle(engine, cutoff=cutoff, london_date="2026-11-23",
                          out_dir=tmp_path / "bundle", symbols=["UKOUSD"],
                          provider="MetaTrader5", provider_routes=routes,
                          external_results={"UKOUSD": external})
    files = bundle["files"]
    root = "instruments/UKOUSD/"
    meta = json.loads(files[root + "capture.json"])
    assert meta["provider"] == "Dukascopy"
    assert meta["provider_instrument"] == "Brent"
    assert meta["capture_id"] == external["capture"]["capture_id"]
    assert meta["engine_revision"] == "ICT2-FIXTURE-REVISION"
    assert meta["cutoff_engine_clock"] == cutoff  # no legacy +7200 adjustment
    assert meta["clock_offset_seconds"] == 0
    assert meta["offset_applied"] is False and meta["engine_cutoff_utc"] == cutoff
    assert set(meta["frames"]) == set(PROFILE)
    assert all(root + "ohlc/" + tf + ".json.gz" in files for tf in PROFILE)
    assert all(root + "charts/" + tf + ".png" in files for tf in PROFILE)
    sidecar = gzip.decompress(files[root + "ohlc/M15.json.gz"])
    payload = json.loads(sidecar)
    assert payload["capture_id"] == external["capture"]["capture_id"]
    assert payload["bars"] == external["capture"]["candles"]["M15"]
    assert hashlib.sha256(sidecar).hexdigest() == meta["frames"]["M15"]["sha256_uncompressed"]
    assert json.loads(files[root + "render_spec.json"])["revision"] == "ICT2-FIXTURE-REVISION"
    analysis = json.loads(files[root + "analysis.json"])
    assert analysis["provider"] == "Dukascopy" and analysis["time_basis"] == "UTC"
    assert analysis["broker_clock_offset_seconds"] == 0
    assert analysis["asof_real_utc"] == pd.Timestamp(cutoff, unit="s", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    quality = json.loads(files["data_quality.json"])
    assert quality["engine_cutoff"] == cutoff and quality["engine_cutoff_utc"] == cutoff
    assert quality["time_basis"] == "UTC" and quality["broker_clock_offset_seconds"] == 0
    assert quality["per_symbol"]["UKOUSD"]["offset_applied"] is False
    assert bundle["manifest"]["coverage"]["coverage_by_symbol_tf"]["UKOUSD"]["M15"]["time_basis"] == "UTC"
    assert bundle["manifest"]["freshness"]["freshness_by_symbol_tf"]["UKOUSD"]["M15"]["offset_applied"] is False
    manifest = bundle["manifest"]
    assert manifest["engine_cutoff"] == cutoff and manifest["engine_cutoff_utc"] == cutoff
    assert manifest["offset_applied"] is False
    assert manifest["provider_by_symbol"]["UKOUSD"]["engine_cutoff"] == cutoff
    report = files[root + "analysis.md"].decode("utf-8")
    assert "provider: `Dukascopy`" in report and "time basis: `UTC`" in report
    assert "MT5 encoded-clock" not in report and "subtract the offset" not in report


@pytest.mark.parametrize(("field", "value", "error"), [
    ("canonical_instrument", "USOUSD", "CANONICAL_SYMBOL_MISMATCH"),
    ("provider_instrument", "WTI", "PROVIDER_INSTRUMENT_MISMATCH"),
    ("provider", "MetaTrader5", "PROVIDER_MISMATCH"),
])
def test_external_capture_rejects_identity_mismatch_without_fallback(tmp_path, field, value, error):
    engine = synthetic_engine()
    engine.ict_chart = lambda *a, **k: (_ for _ in ()).throw(AssertionError("fallback called"))
    engine.capture_profile = lambda *a, **k: (_ for _ in ()).throw(AssertionError("MT5 fallback called"))
    cutoff = expected_cutoff("2026-11-23")
    external = _dukascopy_fixture(cutoff)
    external["capture"][field] = value
    bundle = build_bundle(engine, cutoff=cutoff, london_date="2026-11-23",
                          out_dir=tmp_path / "bundle", symbols=["UKOUSD"],
                          provider_routes={"UKOUSD": {"provider": "Dukascopy", "provider_instrument": "Brent"}},
                          external_results={"UKOUSD": external})
    assert not any(path.startswith("instruments/UKOUSD/ohlc/") for path in bundle["files"])
    assert error in bundle["manifest"]["symbols_unavailable"][0]["reason"]


@pytest.mark.parametrize(("mutation", "error"), [
    ("cutoff", "EXTERNAL_CAPTURE_CUTOFF_MISMATCH"),
    ("future_bar", "EXTERNAL_CAPTURE_BAR_CAUSAL_INVALID"),
    ("duration", "EXTERNAL_CAPTURE_BAR_DURATION_INVALID"),
    ("overlap", "EXTERNAL_CAPTURE_BAR_OVERLAP"),
    ("analysis_close", "EXTERNAL_CAPTURE_ANALYSIS_CLOSE_MISMATCH"),
    ("utc_evidence", "EXTERNAL_CAPTURE_UTC_EVIDENCE_INVALID"),
])
def test_external_capture_rejects_cutoff_and_provenance_mismatch(tmp_path, mutation, error):
    engine = synthetic_engine()
    engine.ict_chart = lambda *a, **k: (_ for _ in ()).throw(AssertionError("fallback called"))
    engine.capture_profile = lambda *a, **k: (_ for _ in ()).throw(AssertionError("MT5 fallback called"))
    cutoff = expected_cutoff("2026-11-23")
    external = _dukascopy_fixture(cutoff)
    capture = external["capture"]
    if mutation == "cutoff":
        capture["engine_cutoff"] += 1
    elif mutation == "future_bar":
        capture["candles"]["M15"][-1]["closed"] = cutoff + 1
    elif mutation == "duration":
        capture["candles"]["H4"][-1]["closed"] -= 1
    elif mutation == "overlap":
        capture["candles"]["D1"][1]["opened"] -= 10
        capture["candles"]["D1"][1]["closed"] -= 10
    elif mutation == "analysis_close":
        external["analyses"]["M15"]["latest_closed"] += 1
    else:
        capture["clock_evidence"]["timestamp_semantics"] = "broker-local-unknown"
    bundle = build_bundle(engine, cutoff=cutoff, london_date="2026-11-23",
                          out_dir=tmp_path / "bundle", symbols=["UKOUSD"],
                          provider_routes={"UKOUSD": {"provider": "Dukascopy", "provider_instrument": "Brent"}},
                          external_results={"UKOUSD": external})
    assert not any(path.startswith("instruments/UKOUSD/ohlc/") for path in bundle["files"])
    assert error in bundle["manifest"]["symbols_unavailable"][0]["reason"]


@pytest.mark.parametrize(("mutation", "error"), [
    ("ohlc", "NATIVE_CAPTURE_OHLC_INVALID"),
    ("duplicate", "NATIVE_CAPTURE_BAR_TIMESTAMP_DUPLICATE_OR_UNORDERED"),
    ("unordered", "NATIVE_CAPTURE_BAR_TIMESTAMP_DUPLICATE_OR_UNORDERED"),
    ("future", "NATIVE_CAPTURE_BAR_CAUSAL_INVALID"),
    ("duration", "NATIVE_CAPTURE_BAR_DURATION_INVALID"),
    ("overlap", "NATIVE_CAPTURE_BAR_OVERLAP"),
])
def test_native_mt5_capture_corruption_fails_before_any_ohlc_or_png(tmp_path, mutation, error):
    engine = synthetic_engine()
    engine.ict_chart = lambda *a, **k: (_ for _ in ()).throw(AssertionError("MT5 fallback/read repeated"))
    cutoff = expected_cutoff("2026-11-23")
    capture = copy.deepcopy(_dukascopy_fixture(cutoff)["capture"])
    capture.update({"provider": "MetaTrader5", "canonical_instrument": "EURUSD",
                    "provider_instrument": "EURUSD.a", "provider_server": "FixtureServer",
                    "application_revision": "fixture-app-rev"})
    if mutation == "ohlc":
        capture["candles"]["H1"][0]["high"] = 74.0
    elif mutation == "duplicate":
        rows = capture["candles"]["M15"]
        rows[1]["opened"] = rows[0]["opened"]
        rows[1]["closed"] = rows[0]["opened"] + TF_SECONDS["M15"]
    elif mutation == "unordered":
        rows = capture["candles"]["H4"]
        rows[1]["opened"] = rows[0]["opened"] - TF_SECONDS["H4"]
        rows[1]["closed"] = rows[1]["opened"] + TF_SECONDS["H4"]
    elif mutation == "future":
        rows = capture["candles"]["M15"]
        rows[-1]["closed"] = cutoff + 1
        rows[-1]["opened"] = rows[-1]["closed"] - TF_SECONDS["M15"]
    elif mutation == "duration":
        capture["candles"]["H1"][-1]["closed"] += 1
    else:
        rows = capture["candles"]["D1"]
        rows[1]["opened"] -= 10
        rows[1]["closed"] -= 10
    native = {"capture_id": capture["capture_id"], "analyses": _dukascopy_fixture(cutoff)["analyses"],
              **capture}
    engine.capture_profile = lambda settings, symbol, engine_cutoff: native
    bundle = build_bundle(engine, cutoff=cutoff, london_date="2026-11-23",
                          out_dir=tmp_path / "bundle", symbols=["EURUSD"],
                          provider="MetaTrader5", broker_offset=7_200)
    assert error in bundle["manifest"]["symbols_unavailable"][0]["reason"]
    assert not any(path.startswith("instruments/EURUSD/ohlc/")
                   or path.startswith("instruments/EURUSD/charts/") for path in bundle["files"])


def test_engine_loader_finds_pinned_tools_after_smc_tools_package_is_loaded(tmp_path):
    pin = tmp_path / "ict2_pin"
    (pin / ".git").mkdir(parents=True)
    (pin / ".git" / "HEAD").write_text("a" * 40, encoding="utf-8")
    modules = {
        "engine/__init__.py": "",
        "engine/bos/__init__.py": "def detect_market_structure(*args, **kwargs): return None\n",
        "engine/daily_motor.py": "def build_daily_motor_snapshot(*args, **kwargs): return None\n",
        "engine/ltf_canonical_feed.py": "def build_ltf_canonical_feed(*args, **kwargs): return None\n",
        "engine/plan.py": "def dealing_range_pd(*args, **kwargs): return None\n",
        "tools/__init__.py": "",
        "tools/displacement.py": "def detect_displacement(*args, **kwargs): return None\n",
    }
    for relative, source in modules.items():
        target = pin / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
    script = r'''
import sys
from pathlib import Path
import tools.london.export_london
import ict
ict.SOURCE = Path(sys.argv[1])
ict.REVISION = "a" * 40
ict.engine.cache_clear()
functions = ict.engine()
import tools.displacement
assert functions[-1] is tools.displacement.detect_displacement
assert Path(tools.displacement.__file__).resolve() == (ict.SOURCE / "tools" / "displacement.py").resolve()
print("PINNED_TOOLS_IMPORT_PASS")
'''
    project_root = Path(__file__).resolve().parents[3]
    result = subprocess.run([sys.executable, "-c", script, str(pin)], cwd=project_root,
                            env=os.environ.copy(), capture_output=True, text=True,
                            timeout=30, check=False)
    assert result.returncode == 0, result.stderr
    assert "PINNED_TOOLS_IMPORT_PASS" in result.stdout


def test_chart_markers_keep_engine_event_ids_and_causal_availability():
    capture = _capture()
    event = {"event_id": "brk_fixture_1", "level": 1.1005,
             "observed_at": 1_000_060, "accept_time": 1_000_120,
             "retest_at": 1_000_180, "current_state": "POI_INVALID",
             "transition_history": [
                 {"from": "OBSERVED", "to": "ACCEPTED_BREAK_WAIT_RETEST",
                  "at": 1_000_120, "reason": "CLOSED_BAR_ACCEPTANCE"},
                 {"from": "ACCEPTED_BREAK_WAIT_RETEST", "to": "POI_INVALID",
                  "at": 1_000_240, "reason": "CLOSED_BAR_INVALIDATION"},
             ]}
    primary = {"symbol": "EURUSD", "asof": 1_000_500,
               "ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": [event]},
               "ict3_breaks": [], "daily_liquidity": {}}
    structure = {"event_id": "bos_m15_fixture", "type": "BOS", "time": 1_000_300,
                 "availability_at": 1_000_300, "price": 1.1005, "origin_tf": "M15"}
    objects = build_chart_objects({"M15": {"structure_events": [structure]}}, primary)
    marker_ids = {row["object_id"] for row in objects["event_markers"]}
    assert "event:brk_fixture_1:observed" in marker_ids
    assert "event:brk_fixture_1:accept" in marker_ids
    assert "event:brk_fixture_1:retest" in marker_ids
    assert any(row.get("to_state") == "POI_INVALID" and row.get("availability_at") == 1_000_240
               for row in objects["event_markers"])
    assert objects["structure_markers"][0]["object_id"] == "bos_m15_fixture"
    pngs, spec = chart_renderer.render_capture(
        capture, symbol="EURUSD", provider="FIXTURE", capture_id="fixture-capture-001",
        revision="fixture-engine", cutoff=capture["engine_cutoff"], objects=objects)
    rendered_ids = {row["id"] for row in spec["charts"]["M15"]["event_markers"]}
    assert "bos_m15_fixture" in rendered_ids
    assert "event:brk_fixture_1:transition:1:POI_INVALID" in rendered_ids
    assert all(row["availability_at"] <= capture["engine_cutoff"]
               for row in spec["charts"]["M15"]["event_markers"])
    assert len(pngs) == 4


def test_native_ict2_structure_projection_uses_per_frame_close_and_real_flags():
    closes = [1_700_000_000 + 60 * i for i in range(5)]
    frame = pd.DataFrame({
        "time": pd.to_datetime(closes, unit="s", utc=True),
        "bos_dir": [1, -1, 1, 0, 0],
        "bos_level": [1.25, 1.24, 1.26, float("nan"), float("nan")],
        "bos_status": ["active", "active", "invalidated", "none", "none"],
        "bos_real": [True, False, True, False, False],
        "choch_dir": [0, 1, 0, -1, -1],
        "choch_proj_level": [float("nan"), 1.245, float("nan"), 1.23, 1.22],
        "choch_status": ["none", "active", "none", "none", "invalidated"],
    })
    events = ict.structure_events_from_frame(frame, "EURUSD", "H1")
    assert [(e["type"], e["time"], e["price"], e["status"]) for e in events] == [
        ("BOS", closes[0], 1.25, "active"),
        ("CHOCH", closes[1], 1.245, "active"),
        ("BOS", closes[2], 1.26, "invalidated"),
        ("CHOCH", closes[4], 1.22, "invalidated"),
    ]
    assert all(e["available_at"] == e["time"] and e["origin_tf"] == "H1" for e in events)
    assert events == ict.structure_events_from_frame(frame, "EURUSD", "H1")
    assert len({e["event_id"] for e in events}) == len(events)
    primary = {"symbol": "EURUSD", "asof": closes[-1] + 120,
               "ict3": {"events": []}, "ict3_breaks": [], "daily_liquidity": {}}
    objects = build_chart_objects({"H1": {"structure_events": events}}, primary)
    capture = _capture()
    for tf in PROFILE:
        interval = TF_SECONDS[tf]
        capture["candles"][tf] = [
            {"opened": closes[0] + i * interval, "closed": closes[0] + (i + 1) * interval,
             "open": 1.1, "high": 1.11, "low": 1.09, "close": 1.105}
            for i in range(12)
        ]
    capture["engine_cutoff"] = closes[0] + 12 * TF_SECONDS["D1"]
    _, spec = chart_renderer.render_capture(
        capture, symbol="EURUSD", provider="FIXTURE", capture_id="fixture-capture-001",
        revision="fixture-engine", cutoff=capture["engine_cutoff"], objects=objects)
    rendered = {row["id"]: row for row in spec["charts"]["H1"]["event_markers"]}
    assert set(rendered) == {event["event_id"] for event in events}
    assert all(rendered[event["event_id"]]["origin_tf"] == "H1" for event in events)
    assert all(rendered[event["event_id"]]["time"] == event["time"]
               == rendered[event["event_id"]]["availability_at"] for event in events)


def test_chart_renderer_rejects_future_structure_availability():
    capture = _capture()
    objects = {"structure_markers": [{
        "object_id": "future-bos", "type": "BOS", "time": 1_000_720,
        "availability_at": capture["engine_cutoff"] + 1, "price": 1.1,
        "origin_tf": "M15",
    }]}
    with pytest.raises(ValueError, match="FUTURE_EVENT_AVAILABILITY"):
        chart_renderer.render_capture(
            capture, symbol="EURUSD", provider="FIXTURE", capture_id="fixture-capture-001",
            revision="fixture-engine", cutoff=capture["engine_cutoff"], objects=objects)


def test_chart_visibly_marks_unclassified_gaps_without_rejecting_capture():
    capture = _capture()
    capture["quality"] = {"M15": {"gap_candidates": [
        {"previous_open": 1_000_000, "next_open": 1_001_800,
         "classification": "UNCLASSIFIED_CALENDAR_GAP"}
    ]}}
    pngs, spec = chart_renderer.render_capture(
        capture, symbol="EURUSD", provider="FIXTURE", capture_id="fixture-capture-001",
        revision="fixture-engine", cutoff=capture["engine_cutoff"])
    assert len(pngs) == 4
    assert spec["certification_status"] == "NO CERTIFICADO"
    assert spec["gaps_pending"] == 1
    assert spec["charts"]["M15"]["visible_labels"][3]["text"] == (
        "NO CERTIFICADO | GAPS PENDIENTES 1 | CALENDARIO PENDIENTE")
    assert spec["charts"]["M15"]["gap_candidates_by_tf"]["M15"][0]["classification"] == "UNCLASSIFIED_CALENDAR_GAP"
