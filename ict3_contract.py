"""Read-only contract for the supported D1/H4/H1/M15 observation profile."""
from dataclasses import dataclass
from typing import Any

CONTRACT_VERSION = "2.0"
SCHEMA_VERSION = "0.3-m15"
MODE = "OBSERVE_ONLY_NO_ORDER"
AUTHORITY_TIMEFRAMES = ("D1", "H4", "H1", "M15")
OPTIONAL_TOP_LEVEL = frozenset({"authority_timeframes"})
FORBIDDEN_KEYS = frozenset({
    "entry", "order", "fill", "lots", "volume", "pnl", "position",
    "cash_value", "balance", "equity", "margin", "ticket", "deal",
})
NUMBER = (int, float)


@dataclass(frozen=True)
class Field:
    kind: Any
    nullable: bool
    unit: str
    source: str
    meaning: str

    def describe(self):
        kind = self.kind
        name = getattr(kind, "__name__", None)
        if name is None:
            name = "|".join(getattr(item, "__name__", str(item)) for item in kind)
        return {"type": name, "nullable": self.nullable, "unit": self.unit,
                "source": self.source, "meaning": self.meaning}


TOP_LEVEL: dict[str, Field] = {
    "schema_version": Field(str, False, "-", "internal", "ICT3 schema version."),
    "mode": Field(str, False, "-", "internal", "Always OBSERVE_ONLY_NO_ORDER."),
    "events": Field(list, False, "-", "daily_break_studies + link_breaks",
                    "Causal records, one per accepted break."),
    "load": Field(dict, False, "-", "ICT profile",
                  "Metadata for the supported read profile."),
    "authority_timeframes": Field(list, False, "-", "active ICT profile",
                                  "Required closed-candle authority timeframes."),
}

EVENT: dict[str, Field] = {
    "event_id": Field(str, False, "-", "daily_break_studies", "Deterministic break identifier."),
    "symbol": Field(str, False, "-", "/api/ict", "Queried symbol."),
    "session_open": Field(int, False, "epoch s", "D1", "Daily session opening."),
    "observed_at": Field(int, False, "epoch s", "M15 closed", "When the event became known."),
    "state_time": Field(int, False, "epoch s", "state machine", "Latest state timestamp."),
    "accept_time": Field(int, True, "epoch s", "M15 closed", "Break acceptance close."),
    "level_name": Field(str, False, "-", "D1", "PDH or PDL."),
    "level": Field(NUMBER, False, "price", "D1", "Observed liquidity level."),
    "direction": Field(int, False, "+1/-1", "D1 + M15", "Break direction."),
    "force": Field(dict, False, "-", "M15 candle", "Signal-candle measurements."),
    "link_state": Field(str, False, "-", "link_breaks", "Causal association result."),
    "current_state": Field(str, False, "-", "state machine", "Current causal state."),
    "retest_at": Field(int, True, "epoch s", "M15 closed", "Observed retest close."),
    "poi_candidates": Field(list, False, "-", "FVG/OB", "Canonical candidate zones."),
    "primary_poi": Field((dict, str), True, "-", "link_breaks", "Primary associated zone."),
    "primary_selection_reason": Field(str, True, "-", "link_breaks", "Primary selection reason."),
    "primary_continuity_status": Field(str, True, "-", "link_breaks", "Continuity status."),
    "primary_continuity_reason": Field(str, True, "-", "link_breaks", "Continuity reason."),
    "transition_history": Field(list, False, "-", "state machine", "State transitions."),
    "window_results": Field(dict, False, "-", "link_breaks", "Observation-window results."),
    "observation_windows": Field(list, False, "-", "link_breaks", "Compared windows."),
    "pending_evidence": Field(list, False, "-", "engine", "Missing evidence at the cutoff."),
    "wait_reason": Field(str, False, "-", "engine", "Observation wait explanation."),
    "entry_authorized": Field(bool, False, "-", "policy", "Always false."),
    "mode": Field(str, False, "-", "policy", "Always OBSERVE_ONLY_NO_ORDER."),
}

LOAD: dict[str, Field] = {
    "frames": Field(list, False, "-", "ICT profile",
                    "Supported timeframes read by the active profile."),
    "load_reason": Field(str, False, "-", "ICT profile",
                         "SUPPORTED_PROFILE_LOADED for successful reads."),
}

TRANSITION: dict[str, Field] = {
    "from": Field(str, False, "-", "state machine", "Previous state."),
    "to": Field(str, False, "-", "state machine", "Next state."),
    "at": Field(int, False, "epoch s", "closed candle", "Transition instant."),
    "reason": Field(str, False, "-", "engine", "Transition reason."),
}

CATALOG = {
    "contract_version": CONTRACT_VERSION,
    "schema_version": SCHEMA_VERSION,
    "mode": MODE,
    "sections": {"ict3": TOP_LEVEL, "event": EVENT, "load": LOAD,
                 "transition": TRANSITION},
}

LEGACY_BREAK_FIELDS = (
    "event_id", "session_open", "source_open", "level_name", "level", "direction",
    "signal_open", "signal_close", "body_ratio", "body_multiple", "close_extension",
    "close_location", "strong_body", "strong_range", "strong_extension", "strong",
    "state", "observed_at", "state_time", "accept_time", "accept_open", "failure_time",
)

WAIT_CASES = {
    "M15_RETEST_OBSERVED": {
        "description": "An M15 retest was observed with closed candles.",
        "wait_reason": "OBSERVATION_ONLY",
        "load_reason": "SUPPORTED_PROFILE_LOADED",
    },
    "OBSERVATION_ONLY": {
        "description": "Active observation-only reading.",
        "wait_reason": "OBSERVATION_ONLY",
        "load_reason": "SUPPORTED_PROFILE_LOADED",
    },
    "SIN_RETEST": {
        "description": "An accepted break is awaiting an observable retest.",
        "wait_reason": "RETEST_NOT_OBSERVED",
        "load_reason": "SUPPORTED_PROFILE_LOADED",
    },
}


def describe():
    return {
        "contract_version": CONTRACT_VERSION,
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "authority_timeframes": list(AUTHORITY_TIMEFRAMES),
        "forbidden_keys": sorted(FORBIDDEN_KEYS),
        "legacy_break_fields": list(LEGACY_BREAK_FIELDS),
        "wait_cases": WAIT_CASES,
        "sections": {
            name: {key: field.describe() for key, field in fields.items()}
            for name, fields in CATALOG["sections"].items()
        },
    }


def _type_ok(value, field):
    if value is None:
        return field.nullable
    if field.kind is bool:
        return isinstance(value, bool)
    if field.kind is NUMBER:
        return isinstance(value, NUMBER) and not isinstance(value, bool)
    if isinstance(field.kind, tuple):
        return isinstance(value, field.kind) and not isinstance(value, bool)
    return isinstance(value, field.kind) and not isinstance(value, bool)


def _check_section(node, fields, label, issues, *, optional=()):
    if not isinstance(node, dict):
        issues.append(f"{label}: expected object, got {type(node).__name__}")
        return
    allowed = frozenset(fields) | frozenset(optional)
    for key, field in fields.items():
        if key not in node:
            if key not in optional:
                issues.append(f"{label}.{key}: missing field")
            continue
        if not _type_ok(node[key], field):
            issues.append(f"{label}.{key}: invalid type or nullability")
    for key in node:
        if key in FORBIDDEN_KEYS:
            issues.append(f"{label}.{key}: forbidden key")
        elif key not in allowed:
            issues.append(f"{label}.{key}: unknown key")


def _check_time(value, label, cutoff, issues):
    if value is not None and cutoff is not None and (
            not isinstance(value, int) or isinstance(value, bool) or value > cutoff):
        issues.append(f"{label}: timestamp is after cutoff")


def validate(block, *, cutoff=None):
    issues = []
    if not isinstance(block, dict):
        return ["ict3: expected object, got " + type(block).__name__]
    _check_section(block, TOP_LEVEL, "ict3", issues, optional=OPTIONAL_TOP_LEVEL)
    if "authority_timeframes" in block and block["authority_timeframes"] != list(AUTHORITY_TIMEFRAMES):
        issues.append("ict3.authority_timeframes: unexpected authority profile")
    if block.get("schema_version") not in (None, SCHEMA_VERSION):
        issues.append("ict3.schema_version: unknown version")
    if block.get("mode") not in (None, MODE):
        issues.append("ict3.mode: unexpected policy")

    events = block.get("events")
    for event in events if isinstance(events, list) else []:
        if not isinstance(event, dict):
            issues.append(f"ict3.event:{type(event).__name__}: expected object")
            continue
        label = "ict3.event:" + str(event.get("event_id", "?"))
        _check_section(event, EVENT, label, issues)
        if event.get("entry_authorized") is not False:
            issues.append(label + ".entry_authorized: must be false")
        if event.get("mode") not in (None, MODE):
            issues.append(label + ".mode: unexpected policy")
        for key in ("observed_at", "state_time", "retest_at", "accept_time"):
            _check_time(event.get(key), label + "." + key, cutoff, issues)
        history = event.get("transition_history")
        for step in history if isinstance(history, list) else []:
            _check_section(step, TRANSITION, label + ".transition", issues)
            if isinstance(step, dict):
                _check_time(step.get("at"), label + ".transition.at", cutoff, issues)

    load = block.get("load")
    if isinstance(load, dict):
        _check_section(load, LOAD, "ict3.load", issues)
        if load.get("frames") != list(AUTHORITY_TIMEFRAMES):
            issues.append("ict3.load.frames: unexpected profile")
        if load.get("load_reason") != "SUPPORTED_PROFILE_LOADED":
            issues.append("ict3.load.load_reason: unexpected value")
    return issues


def assert_valid(block, *, cutoff=None):
    issues = validate(block, cutoff=cutoff)
    if issues:
        raise AssertionError("; ".join(issues))
    return True


def classify_wait(block):
    events = block.get("events") or []
    if any(event.get("current_state") == "ACCEPTED_BREAK_WAIT_RETEST"
           or "RETEST_NOT_OBSERVED" in (event.get("pending_evidence") or [])
           for event in events):
        return "SIN_RETEST"
    if any(event.get("current_state") == "RETESTING_POI" for event in events):
        return "M15_RETEST_OBSERVED"
    return "OBSERVATION_ONLY"


__all__ = [
    "CONTRACT_VERSION", "SCHEMA_VERSION", "MODE", "AUTHORITY_TIMEFRAMES",
    "OPTIONAL_TOP_LEVEL", "FORBIDDEN_KEYS", "Field", "TOP_LEVEL", "EVENT",
    "LOAD", "TRANSITION", "CATALOG", "LEGACY_BREAK_FIELDS", "WAIT_CASES",
    "describe", "validate", "assert_valid", "classify_wait",
]
