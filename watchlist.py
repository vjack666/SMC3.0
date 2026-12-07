"""Pure, read-only ICT 3.0 watchlist builder.

No MT5, no network, no clock. Every input is an already-closed observation at a
single causal cutoff. The same builder is used by the London snapshot exporter
and by the local 8766 dashboard.
"""
from datetime import datetime, timezone
import hashlib

SCHEMA_VERSION = "ict3.watchlist/1.0"
BASELINE_UNAVAILABLE = "BASELINE_UNAVAILABLE"
MAX_SCENARIOS = 3
M15_SECONDS = 900
INVALID_STATES = {"POI_INVALID", "ACCEPTANCE_LOST"}
STATE_PRIORITY = {"RETESTING_POI": 0, "ACCEPTED_BREAK_WAIT_RETEST": 1}
MAX_OBSERVATION_BARS = 32


def _iso_utc(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _scenario_id(symbol, event):
    identity = "|".join(str(event.get(key) or "") for key in
                        ("event_id", "level_name", "direction", "symbol")) or symbol
    return "sc_" + hashlib.sha256(f"{symbol}|{identity}".encode("utf-8")).hexdigest()[:12]


def _events(analysis, cutoff):
    ict3 = (analysis or {}).get("ict3") or {}
    rows = []
    for raw in ict3.get("events") or []:
        observed = int(raw.get("observed_at") or raw.get("accept_time") or 0)
        if not observed or observed > cutoff:
            continue
        if raw.get("current_state") in INVALID_STATES:
            continue
        started = int(raw.get("state_time") or observed)
        expiry = started + 86400
        if expiry <= cutoff:
            continue
        rows.append(raw)
    return rows


def _scenario(symbol, raw, cutoff, prior):
    sid = _scenario_id(symbol, raw)
    started = int(raw.get("state_time") or raw.get("observed_at"))
    expiry = started + 86400
    state_time = started
    return {
        "id": sid,
        "symbol": symbol,
        "current_state": raw.get("current_state"),
        "prior_state": (prior or {}).get(sid, {}).get("current_state"),
        "reason": raw.get("wait_reason") or raw.get("link_state") or
                  (raw.get("analysis") or {}).get("context_reason"),
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "evidence_refs": sorted(set(filter(None, [
            raw.get("event_id"), raw.get("primary_poi", {}).get("zone_id")
            if isinstance(raw.get("primary_poi"), dict) else None,
        ]))),
        "level_to_watch": raw.get("level"),
        "next_condition": raw.get("wait_reason") or "CAUSAL_POI_NOT_CONFIRMED",
        "invalidation": "BREAK_INVALIDATED" if raw.get("pending_evidence") else
                        "NO_STRUCTURAL_INVALIDATION_OBSERVED",
        "expiry_utc": expiry,
        "expiry_utc_iso": _iso_utc(expiry),
        "state_time": state_time,
        "_priority": STATE_PRIORITY.get(raw.get("current_state"), 9),
    }


def _fvg_lifecycle(ctx):
    missing = {"status": "NOT_EXPOSED", "original_zone": None,
               "unfilled_segment": None, "historical_revisit": None,
               "note": "lifecycle_not_present_in_source_snapshot"}
    if not ctx or not isinstance(ctx.get("by_tf"), dict):
        return missing
    live = {"UNTOUCHED", "TOUCHED", "PARTIALLY_MITIGATED"}
    original = None
    unfilled = None
    historical = None
    for frame, block in ctx["by_tf"].items():
        for row in block.get("inside_original") or []:
            life = row.get("lifecycle") or {}
            if life.get("state") in live and life.get("remaining"):
                original = {"tf": frame, "zone_id": row.get("id"),
                            "low": row.get("low"), "high": row.get("high"),
                            "state": life.get("state")}
                unfilled = {"low": life["remaining"].get("low"),
                            "high": life["remaining"].get("high")}
        for row in block.get("candle_only_overlaps") or []:
            life = row.get("lifecycle") or {}
            if life.get("state") in {"FULLY_FILLED", "CLOSED_THROUGH", "TOUCHED"}:
                historical = {"tf": frame, "zone_id": row.get("id"),
                              "state": life.get("state"),
                              "kind": "HISTORICAL_REVISIT_BY_WICK_OR_CLOSE",
                              "signal": False}
    return {"status": "EXPOSED", "original_zone": original,
            "unfilled_segment": unfilled, "historical_revisit": historical,
            "note": "touch_alone_is_never_a_signal"}


def build_watchlist(*, cutoff_utc, symbols, previous=None, source="snapshot",
                    broker_offset_seconds=0):
    """Return a compact radar from closed observations already limited to cutoff."""
    symbols = dict(symbols or {})
    broker_offset = int(broker_offset_seconds or 0)
    prior_map = {row["id"]: row for row in (previous or {}).get("scenarios", [])}
    candidates = {}
    for name in sorted(symbols):
        payload = symbols[name] or {}
        analysis = payload.get("analysis") or {}
        for raw in _events(analysis, cutoff_utc):
            row = _scenario(name, raw, cutoff_utc, prior_map)
            existing = candidates.get(row["id"])
            if existing is None or row["state_time"] >= existing["state_time"]:
                candidates[row["id"]] = row
    ranked = sorted(candidates.values(),
                    key=lambda row: (row["_priority"], -row["state_time"], row["symbol"]))
    scenarios = []
    for row in ranked[:MAX_SCENARIOS]:
        clean = {key: value for key, value in row.items() if not key.startswith("_")}
        scenarios.append(clean)

    symbols_out = {}
    gaps = []
    for name in sorted(symbols):
        payload = symbols[name] or {}
        last_closed = payload.get("last_closed")
        real_last = last_closed - broker_offset if last_closed else None
        symbols_out[name] = {
            "freshness": payload.get("freshness_status") or "UNKNOWN",
            "coverage": {
                "present": bool(payload.get("coverage_present")),
                "last_closed": real_last,
                "last_closed_encoded": last_closed,
                "last_closed_utc_iso": _iso_utc(real_last) if real_last else None,
            },
            "fvg_lifecycle": _fvg_lifecycle(payload.get("fvg_context")),
            "feed_supported": bool(payload.get("feed_supported", True)),
            "auto_watch": bool(payload.get("auto_watch", True)),
        }
        if payload.get("feed_supported") and not payload.get("auto_watch"):
            gaps.append({"symbol": name, "reason": "NOT_IN_AUTO_WATCH",
                         "impact": "NO_AUTOMATIC_M15_RECOMPUTE"})
        elif not payload.get("feed_supported", True):
            gaps.append({"symbol": name, "reason": "FEED_UNAVAILABLE",
                         "impact": "NO_LIVE_COVERAGE"})

    changes = []
    if previous:
        for row in scenarios:
            prior = prior_map.get(row["id"])
            if prior is None:
                changes.append({"id": row["id"], "change": "NEW", "symbol": row["symbol"]})
            elif prior.get("current_state") != row["current_state"]:
                changes.append({"id": row["id"], "change": "STATE_CHANGED",
                                "symbol": row["symbol"],
                                "from": prior.get("current_state"),
                                "to": row["current_state"]})
        current_ids = {row["id"] for row in scenarios}
        for sid, prior in sorted(prior_map.items()):
            if sid not in current_ids:
                changes.append({"id": sid, "change": "NO_LONGER_ACTIVE",
                                "symbol": prior.get("symbol"),
                                "from": prior.get("current_state")})

    return {
        "schema_version": SCHEMA_VERSION,
        "cutoff_utc": int(cutoff_utc),
        "cutoff_utc_iso": _iso_utc(cutoff_utc),
        "source": source,
        "broker_clock_offset_seconds": broker_offset,
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "entry_authorized": False,
        "symbols": symbols_out,
        "scenarios": scenarios,
        "ranking": {
            "order": ["new_or_changed_state", "state_priority", "state_time_desc", "symbol"],
            "explanation": "Deterministic ordering of observation freshness and state, not a probability.",
            "max_scenarios": MAX_SCENARIOS,
        },
        "baseline": {
            "status": "AVAILABLE" if previous else BASELINE_UNAVAILABLE,
            "snapshot_id": (previous or {}).get("snapshot_id"),
            "cutoff_utc": (previous or {}).get("cutoff_utc"),
        },
        "changes": changes,
        "gaps": gaps,
        "empty_reason": None if scenarios else "no_qualifying_scenarios",
    }
