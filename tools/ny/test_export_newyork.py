"""Contract tests for New York's facade over the shared ICT3 session pipeline.

The scheduler, capture runner and publisher are shared with London. These
tests intentionally exercise that public integration instead of the removed
``motor_smc.ny_snapshot`` service API.
"""
from datetime import date, datetime, timezone
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LONDON = TOOLS / "london"
sys.path.insert(0, str(LONDON))

import export_london as exporter  # noqa: E402
import publish_london as publisher  # noqa: E402
import publish_newyork as ny_publisher  # noqa: E402
import session_certification as cert  # noqa: E402
import session_dispatch  # noqa: E402
from session_schedule import SESSIONS  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ny_exporter = _load("ict3_ny_exporter_test", HERE / "export_newyork.py")
ny_runner = _load("ict3_ny_runner_test", HERE / "run_daily.py")
WINDOW = SESSIONS["newyork_0815"]
DAY = date(2026, 11, 27)


def test_opening_cut_uses_market_iana_timezone_and_guayaquil_time():
    session = ny_exporter.resolve_session(str(DAY))
    assert session["open_new_york"].endswith("08:00:00-05:00")
    assert session["open_utc"] == "2026-11-27T13:00:00+00:00"
    assert session["cutoff_utc"] == "2026-11-27T13:15:00+00:00"
    assert session["cutoff_guayaquil"].endswith("08:15:00-05:00")
    assert session["ny_tzname"] == "EST"
    assert session["cutoff_from_schedule"] is True


def test_summer_cut_uses_edt_without_manual_offset_math():
    session = ny_exporter.resolve_session("2026-07-15")
    assert session["open_utc"] == "2026-07-15T12:00:00+00:00"
    assert session["cutoff_utc"] == "2026-07-15T12:15:00+00:00"
    assert session["ny_tzname"] == "EDT"
    assert session["cutoff_guayaquil"].endswith("07:15:00-05:00")


def test_broker_clock_conversion_is_explicit_and_does_not_label_missing_as_utc():
    assert ny_exporter.mt5_clock(1795785300, 7200) == "2026-11-27T15:15:00Z"
    assert ny_exporter.mt5_clock(None, 7200) is None


def test_opening_m15_proof_requires_the_exact_finalized_bar():
    cutoff = int(WINDOW.cutoff(DAY).timestamp())
    opening = cutoff - 900
    bar = {"finalized": True, "open_utc_epoch": opening, "close_utc_epoch": cutoff,
           "open": 1.105, "high": 1.108, "low": 1.102, "close": 1.104}
    proof = {"status": "VERIFIED", "bars": [bar]}
    assert cert._opening_valid(proof, WINDOW, cutoff)
    assert not cert._opening_valid({"status": "VERIFIED", "bars": [dict(bar, finalized=False)]}, WINDOW, cutoff)
    assert not cert._opening_valid({"status": "VERIFIED", "bars": [dict(bar, close_utc_epoch=cutoff + 900)]}, WINDOW, cutoff)
    assert not cert._opening_valid({"status": "VERIFIED", "bars": [bar, bar]}, WINDOW, cutoff)


def test_catalog_routes_exactly_31_mt5_and_two_approved_dukascopy_oils():
    routes = cert.ROUTES
    assert len(routes) == cert.CATALOG_SIZE == 33
    assert sum(route.provider == cert.MT5 for route in routes.values()) == 31
    assert {symbol: route.provider_instrument for symbol, route in routes.items()
            if route.provider == cert.DUKASCOPY} == {"UKOUSD": "Brent", "USOUSD": "WTI"}


def test_new_york_runner_delegates_to_shared_session_pipeline(monkeypatch, tmp_path):
    now = WINDOW.capture_at(DAY).astimezone(timezone.utc)
    calls = []

    def shared_run(repo, window, **kwargs):
        calls.append((repo, window, kwargs))
        return {"status": "LOCAL_DIAGNOSTIC", "advance_gpt": False}

    monkeypatch.setattr(ny_runner.shared, "run_session", shared_run)
    result = ny_runner.run_current_session(
        tmp_path, no_publish=True, scheduled=True,
        now_epoch=int(now.timestamp()), session_date=str(DAY),
    )
    assert result["status"] == "LOCAL_DIAGNOSTIC"
    assert len(calls) == 1
    repo, window, kwargs = calls[0]
    assert repo == tmp_path.resolve()
    assert window is WINDOW
    assert kwargs["requested_day"] == DAY
    assert kwargs["no_publish"] is True
    assert kwargs["now_override"] == now


def test_new_york_runner_rejects_a_date_outside_its_market_clock(monkeypatch, tmp_path):
    now = WINDOW.capture_at(DAY).astimezone(timezone.utc)
    monkeypatch.setattr(ny_runner.shared, "run_session",
                        lambda *args, **kwargs: pytest.fail("wrong date reached capture"))
    with pytest.raises(ValueError, match="fecha de sesión"):
        ny_runner.run_current_session(
            tmp_path, scheduled=True, now_epoch=int(now.timestamp()), session_date="2026-11-30")


def test_dispatch_invokes_new_york_capture_id_without_starting_a_service(monkeypatch, tmp_path):
    now = WINDOW.capture_at(DAY).astimezone(timezone.utc)
    observed = {}

    def fake_run(command, *, cwd, text, encoding, errors, env, stdout, stderr):
        observed.update(command=command, cwd=cwd, env=env)
        return SimpleNamespace(returncode=0, stdout="local fixture run")

    monkeypatch.setattr(session_dispatch.subprocess, "run", fake_run)
    result = session_dispatch.capture(WINDOW, tmp_path)
    assert result["status"] == "CAPTURE_FINISHED"
    assert result["exit_code"] == 0
    assert "--session" in observed["command"]
    assert observed["command"][observed["command"].index("--session") + 1] == "newyork_0815"
    assert observed["command"][observed["command"].index("--engine-root") + 1] == str(LONDON.parents[1])
    assert observed["env"]["ICT3_ACCOUNT_CONFIG"] == str(tmp_path / "data" / "cuenta.json")
    assert observed["cwd"] == tmp_path


def test_dispatch_cli_injects_external_account_and_archive_roots(monkeypatch, tmp_path, capsys):
    import os

    account = tmp_path / "operator" / "cuenta.json"
    archive = tmp_path / "operator" / "history"
    observed = {}

    def fake_dispatch(window, phase, repo, now):
        observed.update(window=window.name, phase=phase, repo=repo,
                        account=os.environ.get("ICT3_ACCOUNT_CONFIG"),
                        archive=os.environ.get("ICT3_DUKASCOPY_ARCHIVE"))
        return 0, {"status": "NOT_SCHEDULED"}

    monkeypatch.setattr(session_dispatch, "dispatch", fake_dispatch)
    code = session_dispatch.main([
        "--repo", str(tmp_path / "runtime"), "--account-config", str(account),
        "--archive-root", str(archive), "--session", "newyork_0815", "--phase", "capture",
    ])

    assert code == 0
    assert observed["window"] == "newyork_0815"
    assert observed["phase"] == "capture"
    assert observed["repo"] == (tmp_path / "runtime").resolve()
    assert observed["account"] == str(account.resolve())
    assert observed["archive"] == str(archive.resolve())


def test_capture_forwards_injected_account_and_archive_paths(monkeypatch, tmp_path):
    account = tmp_path / "operator" / "cuenta.json"
    archive = tmp_path / "operator" / "history"
    observed = {}

    def fake_run(command, *, cwd, text, encoding, errors, env, stdout, stderr):
        observed.update(command=command, cwd=cwd, env=env)
        return SimpleNamespace(returncode=0, stdout="local fixture run")

    monkeypatch.setenv("ICT3_ACCOUNT_CONFIG", str(account))
    monkeypatch.setenv("ICT3_DUKASCOPY_ARCHIVE", str(archive))
    monkeypatch.setattr(session_dispatch.subprocess, "run", fake_run)
    session_dispatch.capture(WINDOW, tmp_path)

    assert observed["env"]["ICT3_ACCOUNT_CONFIG"] == str(account)
    assert observed["env"]["ICT3_DUKASCOPY_ARCHIVE"] == str(archive)


def test_new_york_publisher_facade_delegates_to_shared_fail_closed_gate(monkeypatch, tmp_path):
    calls = []
    expected = {"advance_gpt": True, "status": cert.CERTIFIED, "errors": [],
                "latest": {"session_date": str(DAY), "snapshot_id": "ny-proof",
                           "verified_commit": "a" * 40, "manifest_sha256": "b" * 64,
                           "files_verified": 9}, "main_sha": "c" * 40,
                "raw_manifest": "https://raw.example/manifest.json",
                "raw_readme": "https://raw.example/snapshot_global.md"}
    monkeypatch.setattr(publisher, "promote", lambda repo, window, day:
                        calls.append((repo, window, day)) or {"status": "PUBLISHED"})
    monkeypatch.setattr(publisher, "certify_latest", lambda window, day: expected)

    assert ny_publisher.publish(tmp_path, DAY) == {"status": "PUBLISHED"}
    assert calls == [(tmp_path.resolve(), WINDOW, DAY)]
    proof = ny_publisher.verified_remote_publication(tmp_path, DAY)
    assert proof == {
        "status": "PUBLISHED", "session_date": str(DAY), "snapshot_id": "ny-proof",
        "snapshot_commit": "a" * 40, "latest_commit": "c" * 40,
        "latest_path": "reports/ict3_newyork/latest.json", "files_verified": 9,
        "manifest_sha256": "b" * 64, "verified_remote": True,
    }


def test_new_york_publisher_never_returns_a_partial_pointer_as_verified(monkeypatch, tmp_path):
    monkeypatch.setattr(publisher, "certify_latest", lambda window, day: {
        "advance_gpt": False, "status": "CANONICAL_PARTIAL", "errors": [],
        "latest": {"session_date": str(DAY)}, "main_sha": "c" * 40,
    })
    assert ny_publisher.verified_remote_publication(tmp_path, DAY) is None


def test_interrupted_staging_write_never_creates_canonical_session_directory(monkeypatch, tmp_path):
    staging = tmp_path / "local_diagnostic_newyork"
    canonical = tmp_path / cert.folder_for(WINDOW, DAY)
    bundle = {"out_dir": staging, "files": {"payload.json": b"{}"},
              "manifest": {"snapshot_id": "fixture"},
              "validation": {"ok": True, "status": "PASS"}}
    original = exporter.json_bytes

    def interrupted(document):
        raise OSError("interrupted before manifest")

    monkeypatch.setattr(exporter, "json_bytes", interrupted)
    with pytest.raises(OSError, match="interrupted"):
        exporter.write_bundle(bundle)
    assert not canonical.exists()
    assert not (staging / "manifest.json").exists()
    monkeypatch.setattr(exporter, "json_bytes", original)
