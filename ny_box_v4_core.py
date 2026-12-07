"""Standalone causal NY-box v4; pure, deterministic research, not a trading engine."""
from math import hypot, isfinite, sqrt
from statistics import mean
from typing import NamedTuple

M5, M15 = 300, 900
TICK, PIP = 0.00001, 0.0001
COST_PIPS = (0.0, 0.5, 1.0, 2.0)
HOUR = 3600


class Bar(NamedTuple):
    t: int  # broker-encoded OPEN epoch
    o: float
    h: float
    l: float
    c: float
    vol: int


def valid_bar(b):
    return (all(isfinite(p) and p > 0 for p in (b.o, b.h, b.l, b.c))
            and b.l <= min(b.o, b.c) <= max(b.o, b.c) <= b.h and b.vol >= 0)


def index_bars(rows, period):
    out, duplicates, invalid = {}, set(), 0
    for b in rows:
        if b.t in out or b.t in duplicates:
            out.pop(b.t, None)
            duplicates.add(b.t)
        elif b.t % period == 0 and valid_bar(b):
            out[b.t] = b
        else:
            invalid += 1
    return out, len(duplicates), invalid


def exact(series, start, end, period):
    """Require every requested bar by OPEN, using a half-open interval."""
    rows = [series.get(t) for t in range(start, end, period)]
    return rows if all(b is not None for b in rows) else None


def outcome(m15, anchor, end, high, mid):
    # Opens anchor..anchor+45 are closes anchor+15..anchor+60.
    if anchor + HOUR > end:
        return "CENSORED_SESSION_END"
    segment = exact(m15, anchor, anchor + HOUR, M15)
    if segment is None:
        return "CENSORED_M15_GAP"
    closes = [b.c for b in segment]
    if any(x > high and y > high for x, y in zip(closes, closes[1:])):
        return "BREAK"
    return "REJECTION" if any(x <= mid for x in closes) else "LATERAL"


def pivot_low(m5, candle_open, lower_bound):
    """Most recent trough preceded/followed by consecutive M5 bars.

    Strictly below each immediate neighbor; a second right bar must have
    closed by candidate OPEN (conservative, known for the entire candle).
    """
    for t in range(candle_open - 3 * M5, lower_bound, -M5):
        group = exact(m5, t - M5, t + 3 * M5, M5)
        if group and group[1].l < min(group[0].l, group[2].l):
            return group[1].l
    return None


def m5_gate(m5, a, cutoff):
    if cutoff != a + M15:
        raise ValueError("expected 15 minute decision window")
    segment = exact(m5, a, cutoff, M5)
    if segment is None:
        return "UNAVAILABLE_WINDOW", None
    saw_pivot, missing_pivot = False, False
    for bar in segment:  # CLOSE A+5, A+10, L. No bar opening at L.
        level = pivot_low(m5, bar.t, a - 2 * 86400)
        if level is not None:
            saw_pivot = True
            if bar.c < level:
                return "FIRE", bar.t + M5
        else:
            missing_pivot = True
    if not saw_pivot or missing_pivot:
        return "UNAVAILABLE_PIVOT", None
    return "NO_FIRE", None


def relative_volume(m15, touch):
    old = exact(m15, touch.t - 20 * M15, touch.t, M15)
    avg = mean(b.vol for b in old) if old else 0.0
    return touch.vol / avg if avg > 0 else None


def effort(m5, cutoff):
    old = exact(m5, cutoff - 20 * M5, cutoff, M5)
    if old is None:
        return None
    v0, r0 = mean(b.vol for b in old[:-3]), mean(b.h - b.l for b in old[:-3])
    if min(v0, r0) <= 0:
        return None
    return (mean(b.vol for b in old[-3:]) / v0 > 1.5
            and mean(b.h - b.l for b in old[-3:]) / r0 < 0.8)


def paper_short(m5, a, cutoff, end, box_high):
    stop = round(box_high + TICK, 5)
    known = exact(m5, a, cutoff, M5)
    if known is None:
        return {"status": "VETO_PRE_ENTRY_UNKNOWN", "stop": stop}
    # The touch signal first exists at A. Do not include its own pre-A wick.
    if any(b.h >= stop for b in known):
        return {"status": "VETO_PRE_ENTRY_STOP", "stop": stop}
    if cutoff + HOUR > end:
        return {"status": "VETO_SESSION_END", "stop": stop}
    bar = m5.get(cutoff)
    if bar is None:
        return {"status": "VETO_MISSING_ENTRY_OPEN", "stop": stop}
    entry = bar.o  # exact L only; not the open of a later bar
    risk = round(stop - entry, 5)
    if risk <= 0:
        return {"status": "VETO_GEOMETRY", "stop": stop, "entry": entry}
    target = round(entry - 2 * risk, 5)
    if target <= 0:
        return {"status": "VETO_GEOMETRY", "stop": stop, "entry": entry}
    result = {"entry": entry, "stop": stop, "target": target, "risk": risk, "entered": True}
    for opens in range(cutoff, cutoff + HOUR, M5):
        bar = m5.get(opens)
        if bar is None:
            return {**result, "status": "CENSORED_M5_GAP"}
        if bar.o >= stop:
            price, status = bar.o, "STOP_GAP"
        elif bar.o <= target:
            price, status = target, "TARGET"
        elif bar.h >= stop:
            price, status = stop, "AMBIGUOUS_STOP" if bar.l <= target else "STOP"
        elif bar.l <= target:
            price, status = target, "TARGET"
        elif opens + M5 == cutoff + HOUR:
            price, status = bar.c, "TIME_CLOSE"
        else:
            continue
        return {**result, "status": status, "exit": price,
                "result_bar_open": opens,
                "gross_r": round(entry - price, 5) / risk}
    raise AssertionError("one hour must either resolve or censor")


def study_session(m15, m5, opened, broker_now):
    box = m15.get(opened)
    if opened + M15 > broker_now:
        return None, "OPEN_CANDLE_NOT_CLOSED"
    if box is None:
        return None, "MISSING_OPEN_CANDLE"
    if box.h <= box.l:
        return None, "DEGENERATE_BOX"
    end = (opened // 86400 + 1) * 86400
    for key in range(opened + M15, end, M15):
        if key + M15 > broker_now:
            return None, "SESSION_UNFINISHED_BEFORE_FIRST_TOUCH"
        touch = m15.get(key)
        if touch is None:
            return None, "M15_GAP_BEFORE_FIRST_TOUCH"
        if touch.o < box.h <= touch.h:
            break
    else:
        return None, "NO_FIRST_TOUCH"
    if touch.c >= box.h:
        return None, "FIRST_TOUCH_NOT_REJECTION"
    a, cutoff = touch.t + M15, touch.t + 2 * M15
    r = {"a_broker": a, "l_broker": cutoff, "box_high": box.h, "box_low": box.l,
         "touch_high": touch.h, "touch_close": touch.c, "session_end_broker": end}
    mid = (box.h + box.l) / 2
    rv = relative_volume(m15, touch)
    r.update(relative_volume=rv, volume_over_one=rv > 1 if rv is not None else None,
             outcome_a=outcome(m15, a, end, box.h, mid))
    if cutoff >= end or cutoff > broker_now:
        r.update(decision_available=False, gate="UNAVAILABLE_DECISION",
                 fired_at_broker=None, effort_divergence=None, outcome_l="CENSORED_DECISION",
                 paper_status="NO_DECISION")
        return r, None
    gate, fired = m5_gate(m5, a, cutoff)
    r.update(decision_available=True, gate=gate, fired_at_broker=fired,
             effort_divergence=effort(m5, cutoff), outcome_l=outcome(m15, cutoff, end, box.h, mid))
    r.update({f"paper_{k}": v for k, v in paper_short(m5, a, cutoff, end, box.h).items()})
    return r, None


def wilson(x, n):
    if not n:
        return [None, None]
    z, p = 1.95996398454, x / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0, center - half), min(1, center + half)]


def diff_ci(x, n, y, m):
    """Nominal Wilson-Newcombe CI for disjoint groups; not time-clustered."""
    if not min(n, m):
        return dict(lift=None, ci95=[None, None])
    a, b = x/n, y/m
    al, ah = wilson(x, n)
    bl, bh = wilson(y, m)
    return dict(lift=a-b, ci95=[max(-1, a-b-hypot(a-al,bh-b)),
                               min(1, a-b+hypot(ah-a,b-bl))])
