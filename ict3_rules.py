"""Canonical ICT 3.0 continuation rule chain. Grafo de trading: ICT3-CONT-v1.

The same predicates apply to both sides. Daily/HTF context and Libro 22
are separate observations, not alternative ways to pass this chain.
"""
VERSION = "ICT3-CONT-v1"
TARGETS_OK = "SATISFIED_TP1_3R_TP2_5R"
TERMINAL = {
    "ACCEPTANCE_LOST": "ACCEPTANCE_LOST",
    "POI_INVALID": "POI_INVALID",
    "EXPANSION_NO_ENTRY": "EXPANSION_NO_ENTRY",
}
STAGES = ("direction", "break", "poi", "retest", "m5_data", "defense", "structure", "stop", "targets")


def decision_trace(event, *, lower_ready=False):
    """Return the first blocking condition without changing market evidence."""
    direction = event.get("direction")
    side = "BUY" if direction == 1 else "SELL" if direction == -1 else None
    state = event.get("current_state")
    trace = {"rule": VERSION, "side": side, "outcome": "WAIT", "next_check": None,
             "reason": None, "passed": []}
    if state in TERMINAL:
        return trace | {"outcome": "CLOSED", "reason": TERMINAL[state]}
    checks = (
        (side is not None and event.get("level_name") in
         (None, "PDH" if side == "BUY" else "PDL"), "DIRECTION_LEVEL_MISMATCH"),
        (event.get("accept_time") is not None, "DAILY_BREAK_NOT_ACCEPTED"),
        (bool(event.get("primary_poi")), "CAUSAL_POI_NOT_CONFIRMED"),
        (event.get("retest_at") is not None and state in
         ("RETESTING_POI", "OBSERVABLE_SETUP"), "RETEST_NOT_OBSERVED"),
        (lower_ready, "M5_M1_CONFIRMATION_NOT_LOADED"),
        (event.get("defense_at") is not None, "DEFENSE_NOT_CONFIRMED_M5"),
        (bool(event.get("m5_structure_kind")) and
         event.get("m5_structure_at") is not None, "M5_STRUCTURE_NOT_CONFIRMED"),
        (event.get("stop_price") is not None and event.get("stop_basis") not in
         (None, "NO_STRUCTURAL_STOP") and event.get("target_policy_status") !=
         "NO_STOP_NO_RISK_UNIT", "NO_STRUCTURAL_STOP"),
        (event.get("target_policy_status") == TARGETS_OK
         and event.get("target_price") is not None and event.get("target_price_2") is not None,
         "TARGET_POLICY_" + (event.get("target_policy_status") or "NO_STRUCTURAL_REFERENCE")),
    )
    for stage, (passed, reason) in zip(STAGES, checks):
        if not passed:
            return trace | {"next_check": stage, "reason": reason}
        trace["passed"].append(stage)
    return trace | {"outcome": "OBSERVABLE", "reason": "OBSERVABLE_ONLY_EVIDENCE_COMPLETE"}
