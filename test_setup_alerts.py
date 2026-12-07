"""Focused tests for the supported M15 plan adapter."""
from motor_smc.setup_alerts import book_notice


def _setup(**changes):
    setup = {
        "status": "qualified", "evaluated": 1_700_000_000, "id": "book-1",
        "model": "continuation", "direction": 1, "entry": 1.10,
        "sl": 1.09, "tp": 1.13, "rr": 3.0,
    }
    setup.update(changes)
    return setup


def test_book_notice_uses_only_closed_m15_setup_evidence():
    plan = book_notice(_setup(), 1_700_000_000)
    assert plan["source"] == "Libro 22"
    assert plan["entry"] == 1.10
    assert plan["targets"][0][0] == 1.13
    assert abs(plan["targets"][0][1] - 3.0) < 1e-10


def test_book_notice_rejects_future_or_invalid_geometry():
    assert book_notice(_setup(), 1_700_000_900) is None
    assert book_notice(_setup(sl=1.11), 1_700_000_000) is None
    assert book_notice(_setup(rr=2.0), 1_700_000_000) is None
