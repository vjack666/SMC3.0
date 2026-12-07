"""Pure causal core for the corrected NY-box v2 study.

Bars passed here are already converted to real UTC; `time` is the OPEN of the
MT5 bar and its close is `time + period`. No exchange API, no clock, no writes.
"""
from typing import Dict, List, Optional, Tuple

BAR15 = 900
BAR5 = 300


def mt5_close(bar: dict, period: int) -> int:
    """MT5 timestamps are bar opens; derive the close."""
    return int(bar["time"]) + int(period)


def confirmed_swing_lows(bars: List[dict], test_time: int,
                         confirm_bars: int = 2) -> List[dict]:
    """Swing lows confirmed only by closed bars available at/before test_time."""
    found = []
    for index in range(1, len(bars) - confirm_bars):
        pivot = bars[index]
        before, after = bars[index - 1], bars[index + 1]
        if not (float(pivot["low"]) < float(before["low"])
                and float(pivot["low"]) < float(after["low"])):
            continue
        confirmed_at = mt5_close(bars[index + confirm_bars - 1], BAR5)
        if confirmed_at <= int(test_time):
            found.append({"time": int(pivot["time"]), "low": float(pivot["low"]),
                          "confirmed_at": confirmed_at})
    return found


def m5_filter_at_l(bars: List[dict], a_time: int, l_time: int,
                   confirm_bars: int = 2) -> dict:
    """Did any M5 CLOSE in (A,L] break the last pivot known before that candle?"""
    pivots = confirmed_swing_lows(bars, l_time, confirm_bars)
    if not pivots:
        return {"pivot_available": False, "fired": False, "pivot_low": None,
                "tested": [], "missing": 0}
    tested = [row for row in bars if int(a_time) < int(row["time"]) <= int(l_time)]
    fired = False
    for row in tested:
        known = [p for p in pivots if p["confirmed_at"] <= int(row["time"])]
        if known and float(row["close"]) < known[-1]["low"]:
            fired = True
            break
    expected = int(l_time - a_time) // BAR5
    return {"pivot_available": True, "fired": fired,
            "pivot_low": pivots[-1]["low"], "tested": tested,
            "missing": max(0, expected - len(tested))}


def label_after_l(bars: List[dict], l_time: int, high: float,
                  midpoint: float) -> Tuple[str, bool]:
    """Next four CONTIGUOUS M15 closes strictly after the fixed L horizon."""
    following = sorted((row for row in bars if int(row["time"]) > int(l_time)),
                       key=lambda row: row["time"])[:4]
    if len(following) != 4:
        return "INCOMPLETE", False
    times = [int(row["time"]) for row in following]
    contiguous = all(right - left == BAR15 for left, right in zip(times, times[1:]))
    if not contiguous or times[0] - int(l_time) != BAR15:
        return "INCOMPLETE", False
    closes = [float(row["close"]) for row in following]
    for left, right in zip(closes, closes[1:]):
        if left > high and right > high:
            return "BREAK", True
    if any(value <= midpoint for value in closes):
        return "REJECTION", True
    return "LATERAL", True
