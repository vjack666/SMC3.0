"""Historical M5/M1 notice adapters; active ICT monitoring is M15-only."""
from copy import deepcopy
from math import isfinite

from ict3_confirm import CONFIRMED, OBSERVABLE, RETESTING, attach_confirmations

MODE = "OBSERVE_ONLY_NO_ORDER"
M15 = 900
M5 = 300


def epoch(value):
    return value if type(value) is int else None


def price(value):
    return float(value) if type(value) in (int, float) and isfinite(value) and value > 0 else None


def ratio(side, entry, stop, target):
    entry, stop, target = map(price, (entry, stop, target))
    if type(side) is not int or side not in (-1, 1) or None in (entry, stop, target):
        return None
    risk = (entry - stop) * side
    reward = (target - entry) * side
    return reward / risk if risk > 0 and reward > 0 else None


def recent_retests(analysis, closed):
    block = analysis.get("ict3") or {}
    if block.get("mode") != MODE:
        return []
    return [e for e in block.get("events", []) if e.get("current_state") == RETESTING
            and epoch(e.get("retest_at")) is not None and 0 <= closed - e["retest_at"] <= 32 * M15]


def current_setups(analysis, lower, closed, digits):
    """Rebuild legacy M5/M1 setups at a cutoff; not used by active monitoring."""
    events = recent_retests(analysis, closed)
    rows = lower[2].get("M5", ())
    closes = {r[0] + M5: round(r[4], digits) for r in rows if len(r) >= 5
              and epoch(r[0]) is not None and r[0] + M5 <= closed and price(r[4]) is not None}
    if not events or closed not in closes:
        return []
    block = attach_confirmations({"ict3": {"mode": MODE, "events": deepcopy(events)}},
                                 lower, closed, digits=digits)["ict3"]
    if block["load"]["last_closed_m5"] != closed:
        return []
    return [(e, closes.get(e.get("defense_at"))) for e in block["events"]
            if e.get("current_state") == OBSERVABLE]


def book_notice(setup, closed):
    if (setup.get("status"), setup.get("evaluated")) != ("qualified", closed) or not setup.get("id"):
        return None
    side = setup.get("direction")
    entry, stop, tp = map(price, (setup.get("entry"), setup.get("sl"), setup.get("tp")))
    rr = ratio(side, entry, stop, tp)
    recorded = price(setup.get("rr"))
    if rr is None or recorded is None or not 3 - 1e-8 <= rr <= 5 + 1e-8 or abs(rr - recorded) > .011:
        return None
    return dict(source="Libro 22", id=str(setup["id"]), model=setup.get("model"), side=side,
                entry=entry, stop=stop, targets=[(tp, rr)], zone=None, confirmed=closed)


def ict_notice(event, entry, closed):
    stamp, retest, defense, structure, stop_at = (
        epoch(event.get(k)) for k in ("state_time", "retest_at", "defense_at",
                                    "m5_structure_at", "stop_observed_at"))
    if (event.get("current_state") != OBSERVABLE or event.get("mode") != MODE
            or event.get("entry_authorized") is not False or not event.get("event_id")
            or event.get("target_policy_status") != "SATISFIED_TP1_3R_TP2_5R"
            or event.get("confirmation_state") != CONFIRMED
            or not event.get("m5_structure_kind")
            or None in (stamp, retest, defense, structure, stop_at)
            or not closed - M15 < stamp <= closed or not retest <= defense <= stamp
            or not retest < structure <= stamp or stop_at > stamp):
        return None
    key = event.get("primary_poi")
    poi = next((p for p in event.get("poi_candidates", []) if p.get("zone_id") == key), {})
    low, high = price(poi.get("low")), price(poi.get("high"))
    poi_at = epoch(poi.get("confirmed_at"))
    side, stop, entry = event.get("direction"), price(event.get("stop_price")), price(entry)
    if (not key or low is None or high is None or low >= high or poi.get("kind") not in ("FVG", "OB")
            or poi.get("direction") != side or poi_at is None or poi_at >= retest):
        return None
    levels = {}
    for row in event.get("target_liquidity", []):
        at, tp = epoch(row.get("observed_at")), price(row.get("price"))
        rr = ratio(side, entry, stop, tp)
        if at is not None and at <= stamp and rr is not None and rr >= 3 - 1e-8:
            levels[tp] = rr
    tp1 = price(event.get("target_price"))
    tp2 = price(event.get("target_price_2"))
    if (tp1 not in levels or tp2 not in levels or levels[tp1] < 3 - 1e-8
            or levels[tp2] < 5 - 1e-8 or levels[tp2] <= levels[tp1] + 1e-8):
        return None
    targets = [(tp1, levels[tp1]), (tp2, levels[tp2])]
    return dict(source="ICT 3.0", id=str(event["event_id"]), model=None, side=side, entry=entry,
                stop=stop, targets=targets, zone=(poi["kind"], low, high), confirmed=stamp)
