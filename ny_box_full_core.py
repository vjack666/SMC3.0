"""Pure helpers for the full-history NY-box simulation and volume addendum."""
from calendar import monthrange
from datetime import date, timedelta
from typing import List, Optional, Tuple


def last_sunday(year: int, month: int) -> date:
    day = monthrange(year, month)[1]
    candidate = date(year, month, day)
    return candidate - timedelta(days=(candidate.weekday() + 1) % 7)


def seasonal_dst_broker_offset(day: date) -> int:
    """Exploratory broker scenario: +2 winter, +3 European summer."""
    start, end = last_sunday(day.year, 3), last_sunday(day.year, 10)
    return 10800 if start <= day < end else 7200


def clock_offset(scenario: str, day: date, verified: Optional[int] = None) -> Optional[int]:
    if scenario == "verified":
        return verified
    if scenario == "fixed_plus2":
        return 7200
    if scenario == "seasonal_plus2_plus3":
        return seasonal_dst_broker_offset(day)
    return None


def relative_volume(values: List[float], index: int, window: int = 20) -> Optional[float]:
    """volume_confirm rule: require 20 complete PRIOR bars, never a gate."""
    prior = values[max(0, index - window):index]
    if len(prior) < 20:
        return None
    mean = sum(prior) / len(prior)
    if mean <= 0:
        return None
    return values[index] / mean


def effort_result_at(volumes: List[float], ranges: List[float],
                     lookback: int = 20) -> dict:
    """Wyckoff effort_result: 3 recent vs preceding bars, ratio >1.5 / <0.8."""
    size = max(5, lookback)
    vol, ran = volumes[-size:], ranges[-size:]
    if len(vol) < 3 or len(ran) < 3:
        return {"available": False, "reason": "insufficient"}
    base_v = sum(vol[:-3]) / len(vol[:-3]) if len(vol) > 3 else sum(vol) / len(vol)
    base_r = sum(ran[:-3]) / len(ran[:-3]) if len(ran) > 3 else sum(ran) / len(ran)
    recent_v, recent_r = sum(vol[-3:]) / 3, sum(ran[-3:]) / 3
    vol_ratio = recent_v / base_v if base_v > 0 else 1.0
    range_ratio = recent_r / base_r if base_r > 0 else 1.0
    return {"available": True, "volume_ratio": vol_ratio,
            "range_ratio": range_ratio,
            "divergence": bool(vol_ratio > 1.5 and range_ratio < 0.8)}


def paper_short_r(entry: float, touch_high: float, tick: float,
                  bars: List[Tuple[int, float, float]], max_bars: int = 12) -> dict:
    """Gross close/OHLC-only paper short. Stop wins on ambiguous same bar."""
    stop = round(touch_high + tick, 8)
    risk = stop - entry
    if risk <= 0:
        return {"valid": False, "reason": "geometry_invalid"}
    target = round(entry - 2 * risk, 8)
    for _, high, low in bars[:max_bars]:
        if high >= stop:
            return {"valid": True, "stop": stop, "target": target,
                    "r_multiple": -1.0, "reason": "stop"}
        if low <= target:
            return {"valid": True, "stop": stop, "target": target,
                    "r_multiple": 2.0, "reason": "target"}
    last_index = min(max_bars, len(bars)) - 1
    last = bars[last_index][1] if bars else entry
    return {"valid": True, "stop": stop, "target": target,
            "r_multiple": (entry - last) / risk, "reason": "time_exit"}
