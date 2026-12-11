"""Offline tests for London provenance gates and causal cutoff checks."""
import hashlib
import json
import sys
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_london
import freshness
import opening_m15
import publish_london
import run_daily


ROOT = Path(__file__).resolve().parents[3]


def test_package_imports_share_package_modules_and_guard():
    code = (
        "import sys, types; "
        "sys.modules['publication_guard'] = types.ModuleType('publication_guard'); "
        "from tools.london import export_london, freshness, publish_london, run_daily, publication_guard; "
        "assert run_daily.export_london is export_london; "
        "assert run_daily.freshness is freshness; "
        "assert run_daily.publish_london is publish_london; "
        "assert all(m.require_verified_publication is publication_guard.require_verified_publication "
        "for m in (export_london, freshness, publish_london, run_daily))"
    )
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("module", ["export_london", "freshness", "publish_london", "run_daily"])
@pytest.mark.parametrize("entrypoint", ["script", "module"])
def test_entrypoint_help_loads_without_live_operations(module, entrypoint):
    target = (["-m", f"tools.london.{module}"] if entrypoint == "module"
              else [str(ROOT / "tools" / "london" / f"{module}.py")])
    result = subprocess.run([sys.executable, "-B", *target, "--help"], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout.lower()


@pytest.mark.parametrize("arguments", [
    ["--repo", ".", "--no-publish"],
    ["--repo", ".", "--date", "2026-11-27", "--offset", "7200", "--force"],
])
def test_daily_capture_refuses_unverified_account_and_historical_offset(arguments, monkeypatch):
    monkeypatch.setattr(freshness, "connect_mt5", lambda: pytest.fail("MT5 was contacted"))
    monkeypatch.setattr(publish_london, "push_folder", lambda *a: pytest.fail("publication was attempted"))
    with pytest.raises(RuntimeError, match="approved account identity.*date-specific"):
        run_daily.main(arguments)


def test_direct_live_entrypoints_and_pointer_writer_are_blocked(monkeypatch, tmp_path):
    mt5 = SimpleNamespace(initialize=lambda: pytest.fail("MT5 was contacted"))
    monkeypatch.setitem(sys.modules, "MetaTrader5", mt5)
    with pytest.raises(RuntimeError, match="approved account identity"):
        freshness.connect_mt5()
    with pytest.raises(RuntimeError, match="approved account identity"):
        export_london.load_engine(tmp_path)
    with pytest.raises(RuntimeError, match="approved account identity"):
        export_london.main(["--root", str(tmp_path), "--date", "2026-11-27",
                            "--out", str(tmp_path / "out"), "--broker-offset-seconds", "7200"])
    pointer = tmp_path / "latest.json"
    pointer.write_bytes(b"original")
    with pytest.raises(RuntimeError, match="approved account identity"):
        export_london.write_latest_json(pointer, "fixture", {"ok": True})
    assert pointer.read_bytes() == b"original"
    assert not (tmp_path / "out").exists()


def test_publisher_cli_blocks_before_git_or_network(monkeypatch, tmp_path):
    monkeypatch.setattr(publish_london, "run", lambda *a, **kw: pytest.fail("Git was called"))
    monkeypatch.setattr(publish_london, "remote_bytes", lambda *a: pytest.fail("network was called"))
    with pytest.raises(RuntimeError, match="approved account identity"):
        publish_london.main(["--repo", str(tmp_path), "--folder", "reports/ict3_london"])


def test_freshness_queries_only_the_m15_authority_profile():
    class FakeMT5:
        TIMEFRAME_D1 = "D1"
        TIMEFRAME_H4 = "H4"
        TIMEFRAME_H1 = "H1"
        TIMEFRAME_M15 = "M15"

        def __init__(self):
            self.requested = []

        def symbol_info(self, symbol):
            return object()

        def symbol_select(self, symbol, selected):
            return True

        def copy_rates_from_pos(self, symbol, timeframe, position, count):
            self.requested.append(timeframe)
            return []

    mt5 = FakeMT5()
    report = freshness.build_report(mt5, 1795767300, ["EURUSD"], clock_source="disabled")
    assert mt5.requested == ["D1", "H4", "H1", "M15"]
    assert report["timeframes"] == mt5.requested


@pytest.mark.parametrize("field,frame,value", [
    ("asof", "H1", None),
    ("asof", "M15", -1),
    ("latest_closed", "H4", "invalid"),
    ("latest_closed", "D1", True),
    ("latest_closed", "H1", "future"),
    ("last_closed_by_tf", "M15", "future"),
])
def test_unconfirmed_engine_cutoff_blocks_bundle(tmp_path, field, frame, value):
    engine = export_london.synthetic_engine()
    original = engine.ict_chart
    cutoff = export_london.expected_cutoff("2026-11-27")
    offset = 7200

    def chart(settings, symbol, requested_frame, asof):
        result = original(settings, symbol, requested_frame, asof)
        if requested_frame == frame:
            if field == "last_closed_by_tf":
                result[field]["M15"] = asof + 900
            else:
                result[field] = asof + 900 if value == "future" else value
        return result

    engine.ict_chart = chart
    bundle = export_london.build_bundle(
        engine, cutoff=cutoff, london_date="2026-11-27", out_dir=tmp_path / "output",
        symbols=["EURUSD"], broker_offset=offset,
    )
    assert not bundle["validation"]["ok"]
    assert any(not item["passed"] and item["name"] == "engine_cutoff_confirmed"
               for item in bundle["validation"]["checks"])
    assert bundle["manifest"]["symbols_unavailable"][0]["reason"] == "ENGINE_CUTOFF_NOT_CONFIRMED"
    assert not (tmp_path / "output").exists()


def test_existing_snapshot_directory_is_never_overwritten(tmp_path):
    destination = tmp_path / "snapshot"
    destination.mkdir()
    existing = destination / "manifest.json"
    existing.write_bytes(b"original")
    bundle = {"out_dir": destination, "files": {"payload.json": b"new"},
              "manifest": {"validation_ok": True, "validation_status": "PASS"},
              "validation": {"ok": True, "status": "PASS"}}
    with pytest.raises(FileExistsError):
        export_london.write_bundle(bundle)
    assert existing.read_bytes() == b"original"
    assert not (destination / "payload.json").exists()


def test_failed_validation_does_not_create_snapshot_and_retry_succeeds(tmp_path):
    destination = tmp_path / "reports" / "snapshots" / "london_0815"
    cutoff = export_london.expected_cutoff("2026-11-27")
    engine = export_london.synthetic_engine()
    original = engine.ict_chart

    def bad_chart(settings, symbol, frame, asof):
        result = original(settings, symbol, frame, asof)
        if frame == "M15":
            result["asof"] = asof + 900
        return result

    engine.ict_chart = bad_chart
    with pytest.raises(ValueError, match="without successful validation"):
        export_london.export_snapshot(engine, cutoff=cutoff, london_date="2026-11-27",
                                      out_dir=destination, symbols=["EURUSD"])
    assert not destination.exists()
    assert not destination.parent.exists()
    engine.ict_chart = original
    path, bundle = export_london.export_snapshot(
        engine, cutoff=cutoff, london_date="2026-11-27",
        out_dir=destination, symbols=["EURUSD"],
    )
    assert path == destination
    assert bundle["validation"]["status"] == "PASS"
    assert (destination / "manifest.json").is_file()


@pytest.mark.parametrize("error", [OSError, KeyboardInterrupt])
def test_interrupted_write_leaves_canonical_path_free_for_retry(tmp_path, monkeypatch, error):
    destination = tmp_path / "snapshot"
    bundle = {"out_dir": destination, "files": {"a.json": b"a", "b.json": b"b"},
              "manifest": {"validation_ok": True, "validation_status": "PASS"},
              "validation": {"ok": True, "status": "PASS"}}
    original_write = Path.write_bytes

    def interrupted_write(path, data):
        if path.name == "b.json":
            raise error("simulated interruption")
        return original_write(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_bytes", interrupted_write)
        with pytest.raises(error, match="simulated interruption"):
            export_london.write_bundle(bundle)
    assert not destination.exists()
    assert not list(tmp_path.iterdir())
    assert export_london.write_bundle(bundle) == destination
    assert (destination / "a.json").read_bytes() == b"a"
    assert (destination / "b.json").read_bytes() == b"b"
    assert (destination / "manifest.json").is_file()


@pytest.mark.parametrize("with_evidence", [False, True])
def test_concurrent_destination_is_not_replaced_at_promotion(tmp_path, monkeypatch, with_evidence):
    destination = tmp_path / "snapshot"
    bundle = {"out_dir": destination, "files": {"payload.json": b"new"},
              "manifest": {"validation_ok": True, "validation_status": "PASS"},
              "validation": {"ok": True, "status": "PASS"}}
    promote = export_london._promote_no_replace

    def concurrent_create(staging, target):
        target.mkdir()
        if with_evidence:
            (target / "manifest.json").write_bytes(b"existing evidence")
        promote(staging, target)

    monkeypatch.setattr(export_london, "_promote_no_replace", concurrent_create)
    with pytest.raises(FileExistsError):
        export_london.write_bundle(bundle)
    if with_evidence:
        assert (destination / "manifest.json").read_bytes() == b"existing evidence"
    else:
        assert not list(destination.iterdir())
    assert list(tmp_path.iterdir()) == [destination]


def test_abandoned_attempt_does_not_block_retry_or_get_deleted(tmp_path):
    destination = tmp_path / "snapshot"
    abandoned = tmp_path / ".snapshot.attempt-abandoned"
    abandoned.mkdir()
    (abandoned / "partial.json").write_bytes(b"evidence")
    bundle = {"out_dir": destination, "files": {"payload.json": b"new"},
              "manifest": {"validation_ok": True, "validation_status": "PASS"},
              "validation": {"ok": True, "status": "PASS"}}
    export_london.write_bundle(bundle)
    assert (abandoned / "partial.json").read_bytes() == b"evidence"
    assert (destination / "payload.json").read_bytes() == b"new"


def test_corrupt_staged_file_is_not_promoted(tmp_path, monkeypatch):
    destination = tmp_path / "snapshot"
    bundle = {"out_dir": destination, "files": {"payload.json": b"correct"},
              "manifest": {"validation_ok": True, "validation_status": "PASS"},
              "validation": {"ok": True, "status": "PASS"}}
    original_write = Path.write_bytes

    def corrupted_write(path, data):
        return original_write(path, b"wrong" if path.name == "payload.json" else data)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_bytes", corrupted_write)
        with pytest.raises(OSError, match="does not match bundle"):
            export_london.write_bundle(bundle)
    assert not destination.exists()
    assert not list(tmp_path.iterdir())
    export_london.write_bundle(bundle)
    assert (destination / "payload.json").read_bytes() == b"correct"


def test_daily_invariant_failure_does_not_block_force_retry(tmp_path_factory, monkeypatch):
    tmp_path = tmp_path_factory.mktemp("daily")
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(run_daily, "require_verified_publication", lambda: None)
    monkeypatch.setattr(freshness, "connect_mt5", lambda: SimpleNamespace(shutdown=lambda: None))
    monkeypatch.setattr(freshness, "build_report", lambda *a, **kw: {
        "broker_clock_offset_seconds": 7200, "results": {},
    })
    monkeypatch.setattr(export_london, "load_engine", lambda root: export_london.synthetic_engine())
    monkeypatch.setattr(publish_london, "push_folder",
                        lambda *a, **kw: pytest.fail("publication was attempted"))
    monkeypatch.setattr(run_daily, "run_pytest_invariants",
                        lambda: {"ok": False, "tail": ["synthetic failure"]})
    args = ["--repo", str(tmp_path), "--date", "2026-11-27", "--symbols", "EURUSD",
            "--no-publish", "--force"]
    snapshot = tmp_path / "reports" / "ict3_london" / "snapshots" / "2026-11-27" / "london_0815"
    with pytest.raises(SystemExit, match="invariantes"):
        run_daily.main(args)
    assert not snapshot.exists()

    monkeypatch.setattr(run_daily, "run_pytest_invariants", lambda: {"ok": True, "tail": []})
    assert run_daily.main(args) == 0
    assert (snapshot / "manifest.json").is_file()
    assert (snapshot / "run_log.json").is_file()
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    run_log = next(entry for entry in manifest["files"] if entry["path"] == "run_log.json")
    assert run_log["bytes"] == len((snapshot / "run_log.json").read_bytes())
    assert run_log["sha256"] == hashlib.sha256(
        (snapshot / "run_log.json").read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    before = {p.relative_to(snapshot): p.read_bytes() for p in snapshot.rglob("*") if p.is_file()}
    with pytest.raises(SystemExit, match="no se reemplaza"):
        run_daily.main(args)
    assert {p.relative_to(snapshot): p.read_bytes() for p in snapshot.rglob("*") if p.is_file()} == before


def _fixture_engine(root):
    (root / "motor_smc").mkdir(parents=True)
    (root / "ict.py").write_text(
        "from diario import config\nfrom motor_smc.instrumentos import MT5_SYMBOLS\n"
        "REVISION = 'fixture'\ndef ict_chart(*args): return {}\n", encoding="utf-8"
    )
    (root / "diario.py").write_text("def config(): return {'fixture': True}\n", encoding="utf-8")
    (root / "ict3_link.py").write_text("", encoding="utf-8")
    (root / "motor_smc" / "__init__.py").write_text("", encoding="utf-8")
    (root / "motor_smc" / "instrumentos.py").write_text(
        "MT5_SYMBOLS = ('EURUSD',)\nCATALOG = {}\n", encoding="utf-8"
    )


@pytest.mark.parametrize("module,relative", [
    ("ict", "ict.py"),
    ("diario", "diario.py"),
    ("ict3_link", "ict3_link.py"),
    ("motor_smc", "motor_smc/__init__.py"),
    ("motor_smc.instrumentos", "motor_smc/instrumentos.py"),
])
def test_engine_rejects_foreign_preloaded_modules_before_import(tmp_path, module, relative):
    root, other = tmp_path / "wanted", tmp_path / "other"
    _fixture_engine(root)
    _fixture_engine(other)
    code = (
        "import importlib.util, sys; "
        "from tools.london import export_london as ex; "
        "ex.require_verified_publication = lambda: None; "
        "name, origin = sys.argv[3], sys.argv[2]; "
        "spec = importlib.util.spec_from_file_location(name, origin); "
        "foreign = importlib.util.module_from_spec(spec); sys.modules[name] = foreign; "
        "before = sys.path[:]; "
        "\ntry: ex.load_engine(sys.argv[1])"
        "\nexcept RuntimeError as error: assert 'requested root' in str(error)"
        "\nelse: raise AssertionError('foreign module accepted')"
        "\nassert sys.modules[name] is foreign and sys.path == before"
    )
    result = subprocess.run([sys.executable, "-B", "-c", code, str(root),
                             str(other / relative), module], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_engine_accepts_modules_from_requested_root_and_restores_sys_path(tmp_path):
    root = tmp_path / "wanted"
    _fixture_engine(root)
    code = (
        "import sys; from tools.london import export_london as ex; "
        "ex.require_verified_publication = lambda: None; before = sys.path[:]; "
        "engine = ex.load_engine(sys.argv[1]); "
        "assert engine.REVISION == 'fixture' and engine.config() == {'fixture': True}; "
        "assert engine.MT5_SYMBOLS == ('EURUSD',) and sys.path == before; "
        "\ntry: ex.load_engine(sys.argv[1])"
        "\nexcept RuntimeError as error: assert 'preloaded engine module' in str(error)"
        "\nelse: raise AssertionError('preloaded engine was accepted')"
        "\nassert sys.path == before"
    )
    result = subprocess.run([sys.executable, "-B", "-c", code, str(root)],
                            cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_opening_proof_requires_two_unique_closed_bars_without_lookahead():
    cutoff, offset = 1795768200, 7200

    def bar(opened):
        return {"time": opened + offset, "open": 1.0, "high": 1.2, "low": 0.9, "close": 1.1}

    class FakeMT5:
        TIMEFRAME_M15 = "M15"

        def __init__(self, rows):
            self.rows = rows
            self.calls = []

        def copy_rates_from_pos(self, symbol, frame, position, count):
            self.calls.append((symbol, frame, position, count))
            return self.rows

    first, second = bar(cutoff - 1800), bar(cutoff - 900)
    mt5 = FakeMT5([first, second, bar(cutoff)])
    proof = opening_m15.collect(mt5, "EURUSD", cutoff, offset, cutoff)
    assert mt5.calls == [("EURUSD", "M15", 1, 512)]
    assert opening_m15.proof_valid(proof, cutoff)
    assert opening_m15.collect(FakeMT5([first, first, second]), "EURUSD", cutoff,
                               offset, cutoff)["reason"] == "DUPLICATE_M15_1"
    assert opening_m15.collect(FakeMT5([first]), "EURUSD", cutoff,
                               offset, cutoff)["reason"] == "MISSING_M15_2"
    assert opening_m15.collect(FakeMT5([first, second]), "EURUSD", cutoff,
                               offset, cutoff - 1)["reason"] == "BEFORE_CUTOFF"
    proof["bars"][1]["close_utc_epoch"] += 900
    assert not opening_m15.proof_valid(proof, cutoff)


def test_opening_proof_rejects_nonfinite_and_invalid_prices():
    assert not opening_m15.valid_ohlc({"open": 1, "high": float("inf"), "low": 0, "close": 1})
    assert not opening_m15.valid_ohlc({"open": 1, "high": 0.5, "low": 0, "close": 1})
