import json
from pathlib import Path
from datetime import datetime
import uuid

import pytest

import server_lifecycle
from tools import run_ict3_supervisor as entry


@pytest.fixture
def entry_case():
    root = Path.cwd() / (".ict3-entry-case-" + uuid.uuid4().hex)
    root.mkdir()
    try:
        yield root
    finally:
        for child in root.iterdir():
            child.unlink()
        root.rmdir()


def test_entry_calls_supervisor_operation_and_logs_exit(entry_case, monkeypatch):
    log_path = entry_case / "entry.log"
    monkeypatch.setattr(entry, "PRIMARY_LOG", log_path)
    monkeypatch.setattr(entry, "FALLBACK_LOG", entry_case / "fallback.log")
    monkeypatch.setattr(server_lifecycle, "main", lambda argv, **_kwargs: 0 if argv == ["supervisor"] else 99)

    assert entry.run() == 0
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert [event["event"] for event in events] == ["entry_started", "entry_returned"]
    assert events[-1]["exit_code"] == 0


def test_entry_logs_import_or_runtime_failure(entry_case, monkeypatch):
    log_path = entry_case / "entry.log"
    monkeypatch.setattr(entry, "PRIMARY_LOG", log_path)
    monkeypatch.setattr(entry, "FALLBACK_LOG", entry_case / "fallback.log")

    def fail(_argv, **_kwargs):
        raise RuntimeError("controlled entry failure")

    monkeypatch.setattr(server_lifecycle, "main", fail)
    assert entry.run() == 1
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert events[-1]["event"] == "entry_failed"
    assert events[-1]["error"] == "controlled entry failure"
    assert "RuntimeError" in events[-1]["traceback"]



def test_entry_captures_supervisor_diagnostic_when_primary_is_private(entry_case, monkeypatch):
    path = entry_case / "fallback.log"
    monkeypatch.setattr(entry, "PRIMARY_LOG", entry_case / "primary.log")
    monkeypatch.setattr(entry, "FALLBACK_LOG", path)
    def fail(_argv, *, startup_diagnostic):
        startup_diagnostic("supervisor_startup_failed", error_type="PermissionError", error="controlled")
        return 1

    monkeypatch.setattr(server_lifecycle, "main", fail)
    assert entry.run() == 1
    assert json.loads(path.read_text(encoding="utf-8"))["error_type"] == "PermissionError"


@pytest.mark.parametrize(("day", "operation"), [(7, "start"), (11, "reconcile-weekend")])
def test_weekly_task_uses_existing_supervisor_commands(entry_case, monkeypatch, day, operation):
    class Clock:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, day, 15, tzinfo=tz)

    actions = []
    monkeypatch.setattr(entry, "datetime", Clock)
    monkeypatch.setattr(entry, "PRIMARY_LOG", entry_case / "entry.log")
    monkeypatch.setattr(server_lifecycle, "main", lambda args, **_: actions.extend(args) or 0)
    assert entry.run(["weekly-cycle"]) == 0
    assert actions == [operation]
