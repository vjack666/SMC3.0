"""Tests for the terminal M15-safe ICT3 decision contract."""
import pytest

from ict3_rules import STAGES, decision_trace


@pytest.mark.parametrize("side,level", [(1, "PDH"), (-1, "PDL")])
def test_terminal_contract_completes_at_m15_retest(side, level):
    event = {
        "direction": side, "level_name": level, "accept_time": 900,
        "primary_poi": "zone-1", "retest_at": 1800,
        "current_state": "RETESTING_POI",
    }
    trace = decision_trace(event)
    assert trace["outcome"] == "OBSERVABLE"
    assert trace["reason"] == "M15_OBSERVATION_COMPLETE"
    assert trace["passed"] == list(STAGES)


def test_terminal_contract_reports_first_missing_m15_condition():
    event = {"direction": 1, "level_name": "PDH",
             "current_state": "ACCEPTED_BREAK_WAIT_RETEST"}
    trace = decision_trace(event)
    assert trace["reason"] == "DAILY_BREAK_NOT_ACCEPTED"
    assert trace["next_check"] == "break"
    event["accept_time"] = 900
    assert decision_trace(event)["reason"] == "CAUSAL_POI_NOT_CONFIRMED"


def test_terminal_closed_states_do_not_request_further_evidence():
    for state in ("ACCEPTANCE_LOST", "POI_INVALID", "EXPANSION_NO_ENTRY"):
        trace = decision_trace({"current_state": state})
        assert trace["outcome"] == "CLOSED"
        assert trace["reason"] == state
        assert trace["passed"] == []
