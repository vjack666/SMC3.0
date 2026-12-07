import json
import hashlib
import sys
from types import SimpleNamespace
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import certify_0815 as cert
import london_window


DATE = "2026-11-30"


def configure_remote(monkeypatch, *, valid=True):
    cutoff = london_window.resolve_cutoff(DATE, minute=15)
    deadline = london_window.resolve_cutoff(DATE, minute=40)
    folder = f"reports/ict3_london/snapshots/{DATE}/london_0815"
    latest = {
        "status": "VALIDATED", "validation_status": "PASS", "london_date": DATE,
        "path": folder, "manifest": folder + "/manifest.json",
        "snapshot_cutoff_utc": cutoff["cutoff_utc_epoch"],
        "snapshot_cutoff_london": cutoff["cutoff_london_iso"],
        "engine_mode": "OBSERVE_ONLY_NO_ORDER", "verified_commit": "a" * 40,
        "snapshot_id": "london0815_fixture", "published_at_utc": "2026-11-30T08:20:00Z",
        "snapshot_remote_verified_at_utc": "2026-11-30T08:21:00Z",
    }
    validation = {"ok": valid, "status": "PASS" if valid else "FAIL"}
    validation_bytes = json.dumps(validation).encode()
    manifest = {
        "validation_ok": valid, "validation_status": "PASS" if valid else "FAIL",
        "provider": "MetaTrader5", "london_date": DATE,
        "snapshot_cutoff_utc": cutoff["cutoff_utc_epoch"],
        "snapshot_cutoff_london": cutoff["cutoff_london_iso"],
        "engine_mode": "OBSERVE_ONLY_NO_ORDER", "snapshot_id": latest["snapshot_id"],
        "broker_clock_offset_seconds": 7200,
        "symbols_requested": ["EURUSD", "EURCAD"],
        "symbols_exported": ["EURUSD"], "symbols_unavailable": ["EURCAD"],
        "freshness": {"engine_cutoff": cutoff["cutoff_utc_epoch"] + 7200,
                      "freshness_by_symbol_tf": {"EURUSD": {"M15": {
                          "last_closed": cutoff["cutoff_utc_epoch"] + 7200,
                          "freshness_status": "FRESH"}}}},
        "coverage": {"coverage_by_symbol_tf": {"EURUSD": {"M15": {
            "present": True, "last_closed": cutoff["cutoff_utc_epoch"] + 7200}}}},
        "file_count": 1,
        "files": [{"path": "validation.json", "bytes": len(validation_bytes),
                   "sha256": hashlib.sha256(validation_bytes).hexdigest()}],
    }
    monkeypatch.setattr(cert, "remote_main_sha", lambda: "b" * 40)
    monkeypatch.setattr(cert.publisher, "remote_bytes", lambda path, sha: json.dumps(
        latest if path.endswith("latest.json") else
        manifest if path.endswith("manifest.json") else validation).encode())
    now = datetime.fromtimestamp(deadline["cutoff_utc_epoch"] + 60, timezone.utc)
    return now, latest


def test_certification_passes_checks_but_does_not_claim_unobserved_task(monkeypatch, tmp_path):
    now, _ = configure_remote(monkeypatch)
    result = cert.certify(tmp_path, DATE, now=now,
                          scheduler_evidence={"ok": False, "reason": "task_not_registered"})
    assert result["production_status"] == "PENDING_SCHEDULED_VALIDATION"
    assert not result["failures"]
    assert result["checks"]["closed_m15_and_symbol_coverage"]["status"] == "PASS"
    assert result["checks"]["publication_and_remote_verification_before_0840"]["status"] == "PASS"


def test_certification_only_claims_production_when_scheduler_invocation_is_observed(monkeypatch, tmp_path):
    now, _ = configure_remote(monkeypatch)
    result = cert.certify(tmp_path, DATE, now=now, scheduler_evidence={
        "ok": True, "task_name": cert.TASK_NAME, "last_run_london": "2026-11-30T08:40:00+00:00"})
    assert result["production_status"] == "PRODUCTION_VERIFIED"


def test_certification_rejects_late_remote_verification(monkeypatch, tmp_path):
    now, latest = configure_remote(monkeypatch)
    latest["snapshot_remote_verified_at_utc"] = "2026-11-30T08:40:01Z"
    result = cert.certify(tmp_path, DATE, now=now,
                          scheduler_evidence={"ok": True, "task_name": cert.TASK_NAME})
    assert result["production_status"] == "FAILED"
    assert "publication_and_remote_verification_before_0840" in result["failures"]


def test_certification_rejects_non_mt5_or_unaccounted_symbols(monkeypatch, tmp_path):
    now, _ = configure_remote(monkeypatch)
    original = cert.publisher.remote_bytes
    def read(path, sha):
        value = json.loads(original(path, sha))
        if path.endswith("manifest.json"):
            value["provider"] = "MOCK"
            value["symbols_unavailable"] = []
        return json.dumps(value).encode()
    monkeypatch.setattr(cert.publisher, "remote_bytes", read)
    result = cert.certify(tmp_path, DATE, now=now,
                          scheduler_evidence={"ok": True, "task_name": cert.TASK_NAME})
    assert result["production_status"] == "FAILED"
    assert "real_source_and_cutoff" in result["failures"]
    assert "closed_m15_and_symbol_coverage" in result["failures"]


def test_recovered_manual_run_outside_0840_window_is_not_certified(monkeypatch, tmp_path):
    now, _ = configure_remote(monkeypatch)
    now = now.replace(hour=9, minute=1)
    monkeypatch.setattr(cert, "remote_main_sha", lambda: (_ for _ in ()).throw(
        AssertionError("an out-of-window trigger must not read remote data")))
    monkeypatch.setattr(cert, "scheduled_task_evidence", lambda *_: (_ for _ in ()).throw(
        AssertionError("an out-of-window trigger must not claim scheduler evidence")))
    result = cert.certify(tmp_path, DATE, now=now)
    assert result["production_status"] == "SKIPPED_OUTSIDE_SCHEDULE_WINDOW"
    assert result["checks"]["scheduled_execution_window"]["status"] == "SKIPPED"
    assert result["failures"] == []


def test_nonmatching_daily_trigger_does_not_overwrite_certification(monkeypatch, tmp_path, capsys):
    now = datetime.fromisoformat("2026-11-30T07:40:00+00:00")
    monkeypatch.setattr(cert, "utc_now", lambda: now)
    monkeypatch.setattr(cert, "remote_main_sha", lambda: (_ for _ in ()).throw(
        AssertionError("a nonmatching DST trigger must be a no-op")))
    output = (tmp_path / cert.BASE / "certifications" / DATE / "london_0815_0840.json")
    output.parent.mkdir(parents=True)
    output.write_text("prior evidence", encoding="utf-8")
    assert cert.main(["--repo", str(tmp_path), "--date", DATE]) == 0
    assert output.read_text(encoding="utf-8") == "prior evidence"
    assert json.loads(capsys.readouterr().out)["production_status"] == \
        "SKIPPED_OUTSIDE_SCHEDULE_WINDOW"


def test_task_scheduler_last_run_must_match_the_current_london_0840(monkeypatch):
    monkeypatch.setattr(cert.os, "name", "nt")
    monkeypatch.setattr(cert.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout=json.dumps({"TaskName": cert.TASK_NAME,
                                        "LastRunTime": "2026-11-30T03:40:00.0000000-05:00"})))
    now_london = datetime.fromisoformat("2026-11-30T08:41:00+00:00")
    assert cert.scheduled_task_evidence(now_london)["ok"] is True


def test_task_scheduler_history_does_not_accept_old_or_wrong_named_runs(monkeypatch):
    monkeypatch.setattr(cert.os, "name", "nt")
    monkeypatch.setattr(cert.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout=json.dumps({"TaskName": "other_task",
                                        "LastRunTime": "2026-11-30T03:40:00-05:00"})))
    now_london = datetime.fromisoformat("2026-11-30T08:41:00+00:00")
    evidence = cert.scheduled_task_evidence(now_london)
    assert evidence["ok"] is False
    assert evidence["reason"] == "last_run_not_today_at_0840"
