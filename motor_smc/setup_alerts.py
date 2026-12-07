"""Plan adapters for the supported M15 monitoring profile."""
from math import isfinite

MODE = "OBSERVE_ONLY_NO_ORDER"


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
