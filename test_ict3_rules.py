"""Historical decision-trace rules retained for legacy M5/M1 evidence."""
from copy import deepcopy

import pytest

from ict import complete_ict_observation
from ict3_rules import STAGES, TARGETS_OK, decision_trace
from test_ict3_confirm import DIGITS, T0, bullish_bars, make_event, make_result, source


@pytest.mark.parametrize("side,level,action", [(1, "PDH", "BUY"), (-1, "PDL", "SELL")])
def test_symmetry_and_ordered_if_not(side, level, action):
    event = {"direction": side, "level_name": level, "current_state": "ACCEPTED_BREAK_WAIT_RETEST"}
    def status():
        return decision_trace(event, lower_ready=event.get("has_data", False))

    assert (status()["side"], status()["reason"]) == (action, "DAILY_BREAK_NOT_ACCEPTED")
    cases = (
        ({"accept_time": 1}, "CAUSAL_POI_NOT_CONFIRMED"),
        ({"primary_poi": "same_impulse"}, "RETEST_NOT_OBSERVED"),
        ({"current_state": "RETESTING_POI", "retest_at": 2}, "M5_M1_CONFIRMATION_NOT_LOADED"),
        ({"has_data": True}, "DEFENSE_NOT_CONFIRMED_M5"),
        ({"defense_at": 3}, "M5_STRUCTURE_NOT_CONFIRMED"),
        ({"m5_structure_kind": "BOS", "m5_structure_at": 4}, "NO_STRUCTURAL_STOP"),
        ({"stop_basis": "ORIGIN_SWING_INTACT", "stop_price": 1.0, "target_policy_status": "TP1_BELOW_3R"},
         "TARGET_POLICY_TP1_BELOW_3R"),
        ({"target_policy_status": TARGETS_OK, "target_price": 1.1, "target_price_2": 1.2},
         "OBSERVABLE_ONLY_EVIDENCE_COMPLETE"),
    )
    for evidence, reason in cases:
        event.update(evidence)
        assert status()["reason"] == reason
    assert (status()["outcome"], status()["passed"]) == ("OBSERVABLE", list(STAGES))
    event["current_state"] = "POI_INVALID"
    assert (status()["outcome"], status()["reason"]) == ("CLOSED", "POI_INVALID")


def test_mismatched_side_is_not_a_buy_or_sell_verdict():
    event = dict(make_event(), level_name="PDH", direction=-1)
    assert decision_trace(event)["reason"] == "DIRECTION_LEVEL_MISMATCH"


def test_same_snapshot_and_lower_data_do_not_mutate_cached_analysis():
    cut = T0 + 1200
    raw = make_result([make_event()])
    raw["asof"] = cut
    before = deepcopy(raw)
    lower = source(bullish_bars())
    live, _, _ = complete_ict_observation(raw, DIGITS, lambda: lower)
    replay, _, _ = complete_ict_observation(raw, DIGITS, lambda: lower, cut)
    assert raw == before
    assert live == replay
    assert live["ict3"]["load"]["last_closed_m5"] == cut
    assert live["ict3"]["events"][0]["entry_authorized"] is False
