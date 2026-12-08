import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import session_dispatch
from session_schedule import SESSIONS, describe_phase, windows_task_plan


@pytest.mark.parametrize(
    ("day", "london_capture", "london_read", "ny_capture", "ny_read"),
    [
        (date(2026, 3, 6), "03:20", "03:40", "08:16", "08:30"),
        (date(2026, 3, 9), "03:20", "03:40", "07:16", "07:30"),
        (date(2026, 3, 30), "02:20", "02:40", "07:16", "07:30"),
        (date(2026, 10, 23), "02:20", "02:40", "07:16", "07:30"),
        (date(2026, 10, 26), "03:20", "03:40", "07:16", "07:30"),
        (date(2026, 11, 2), "03:20", "03:40", "08:16", "08:30"),
    ],
)
def test_market_local_schedule_uses_independent_dst(day, london_capture, london_read, ny_capture, ny_read):
    london = SESSIONS["london_0815"]
    london_0830 = SESSIONS["london_0830"]
    new_york = SESSIONS["newyork_0815"]
    assert london.cutoff(day).time() == new_york.cutoff(day).time() == time(8, 15)
    assert london_0830.cutoff(day).time() == time(8, 30)
    assert london_0830.capture_at(day) - london.capture_at(day) == timedelta(minutes=15)
    assert london_0830.read_at(day) == london.read_at(day)
    for window, phase, expected in [
        (london, "capture", london_capture),
        (london, "read", london_read),
        (new_york, "capture", ny_capture),
        (new_york, "read", ny_read),
    ]:
        assert describe_phase(window, phase, day)["guayaquil"][11:] == f"{expected}:00-05:00"


@pytest.mark.parametrize("day", [date(2026, 1, 15), date(2026, 7, 15)])
def test_only_one_utc_trigger_is_due_per_market_phase(day):
    plan = windows_task_plan(day.year)
    assert len(plan) == 6
    for entry in plan:
        window = SESSIONS[entry["session"]]
        instants = [datetime.combine(day, time.fromisoformat(value), timezone.utc)
                    for value in entry["utc_times"]]
        assert len(instants) == 2
        assert sum(window.is_due(entry["phase"], instant) for instant in instants) == 1


def test_plan_carries_independent_london_new_york_and_guayaquil_dst_evidence():
    plan = windows_task_plan(2026)
    assert {SESSIONS[item["session"]].timezone for item in plan} == {
        "Europe/London", "America/New_York"
    }
    for item in plan:
        window = SESSIONS[item["session"]]
        for example in item["examples"]:
            market = datetime.fromisoformat(example["market"])
            utc = datetime.fromisoformat(example["utc"])
            guayaquil = datetime.fromisoformat(example["guayaquil"])
            assert market.tzinfo is not None
            assert utc.tzinfo is not None and utc.utcoffset() == timedelta(0)
            assert guayaquil.tzinfo is not None
            assert market.astimezone(timezone.utc) == utc
            assert guayaquil.utcoffset() == timedelta(hours=-5)
            assert guayaquil == utc.astimezone(guayaquil.tzinfo)
            assert market.utcoffset() == window.cutoff(market.date()).utcoffset()


def test_market_windows_close_at_read_deadline_and_skip_weekends():
    window = SESSIONS["newyork_0815"]
    day = date(2026, 3, 9)
    capture_at = window.capture_at(day)
    read_at = window.read_at(day)
    assert not window.is_due("capture", window.cutoff(day))
    assert window.is_due("capture", capture_at)
    assert not window.is_due("capture", read_at)
    assert window.is_due("read", read_at)
    assert not window.is_due("read", read_at + timedelta(minutes=1))
    assert not window.is_due("capture", window.capture_at(date(2026, 3, 8)))


@pytest.mark.parametrize(
    ("reply", "expected_code", "expected_advance"),
    [
        ({"status": "CANONICAL_CERTIFIED", "advance_gpt": True, "errors": [],
          "latest": {"snapshot_id": "current-proof"},
          "main_sha": "a" * 40,
          "raw_manifest": "https://raw.githubusercontent.com/vjack666/SMC3.0/" + "b" * 40 + "/manifest.json",
          "raw_readme": "https://raw.githubusercontent.com/vjack666/SMC3.0/" + "b" * 40 + "/snapshot_global.md"},
         0, True),
        ({"status": "validated", "advance_gpt": True}, 2, False),
        ({"status": "CANONICAL_CERTIFIED", "advance_gpt": False}, 2, False),
        ({"status": "CANONICAL_CERTIFIED", "advance_gpt": True,
          "latest": {"snapshot_id": "missing-immutable-paths"}}, 2, False),
        ({"status": "CANONICAL_CERTIFIED", "advance_gpt": True, "errors": ["hash mismatch"]}, 2, False),
        ({"status": "NO_TODAY_SNAPSHOT", "advance_gpt": False}, 2, False),
    ],
)
def test_reader_gates_gpt_on_same_session_remote_certifier(reply, expected_code, expected_advance):
    window = SESSIONS["london_0830"]
    day = date(2026, 12, 8)

    def fake_certification(actual_window, actual_day):
        assert actual_window.latest_path == "reports/ict3_london/latest_0830.json"
        assert actual_day == day
        return reply

    code, report = session_dispatch.dispatch(window, "read", Path.cwd(), window.read_at(day),
                                            read_action=fake_certification)
    assert code == expected_code
    assert report["advance_gpt"] is expected_advance
    assert report["entry_authorized"] is False
    assert ("latest" in report) is expected_advance
    for field in ("main_sha", "raw_manifest", "raw_readme"):
        if expected_advance:
            assert report[field] == reply[field]
        else:
            assert field not in report


def test_actual_reader_rejects_historical_pointer_at_different_market_date(monkeypatch):
    import publish_london

    window = SESSIONS["newyork_0815"]
    main_sha = "a" * 40
    latest_path = window.latest_path
    prior_latest = {
        "status": "VALIDATED",
        "session_date": "2026-12-01",
        "path": "reports/ict3_newyork/snapshots/2026-12-01/newyork_0815",
    }
    monkeypatch.setattr(publish_london, "remote_head", lambda: main_sha)

    def simulated_remote(path, ref):
        assert (path, ref) == (latest_path, main_sha)
        return json.dumps(prior_latest).encode("utf-8")

    monkeypatch.setattr(publish_london, "remote_bytes", simulated_remote)
    code, report = session_dispatch.dispatch(window, "read", Path.cwd(),
                                            window.read_at(date(2026, 12, 8)))
    assert code == 2
    assert report["status"] == "CANONICAL_BLOCKED"
    assert report["advance_gpt"] is False
    assert "latest" not in report


def test_wrong_dst_trigger_and_capture_do_not_advance_gpt():
    window = SESSIONS["london_0815"]
    day = date(2026, 12, 8)

    def unexpected(*args):
        pytest.fail("The action must not run outside its market window.")

    wrong_trigger = window.capture_at(day) - timedelta(hours=1)
    code, report = session_dispatch.dispatch(window, "capture", Path.cwd(), wrong_trigger,
                                            capture_action=unexpected)
    assert code == 0
    assert report["status"] == "NOT_SCHEDULED"
    assert report["advance_gpt"] is False

    def failed_capture(*args):
        return {"status": "CAPTURE_FAILED", "exit_code": 1, "output": "validation failed"}

    code, report = session_dispatch.dispatch(window, "capture", Path.cwd(), window.capture_at(day),
                                            capture_action=failed_capture, read_action=unexpected)
    assert code == 1
    assert report["status"] == "CAPTURE_FAILED"
    assert report["advance_gpt"] is False
