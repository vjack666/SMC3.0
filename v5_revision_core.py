"""Frozen causal core for the v5 FVG-only revision. Pure: no MT5, clock or IO."""
import hashlib
from typing import Dict, List, Optional

H4 = 14400
HORIZON = 3


def d1_id(tf: str, formation: int, kind: str) -> str:
    raw = f"{tf}|{int(formation)}|{kind}"
    return "z_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def valid_fvg_formation(bars: List[dict], index: int, period: int = H4) -> bool:
    if index < 2 or index >= len(bars):
        return False
    a, b, c = bars[index - 2], bars[index - 1], bars[index]
    if int(b["time"]) - int(a["time"]) != period or int(c["time"]) - int(b["time"]) != period:
        return False
    return float(c["low"]) > float(a["high"]) or float(c["high"]) < float(a["low"])


def fvg_from_three(bars: List[dict], index: int, period: int = H4) -> Optional[dict]:
    if not valid_fvg_formation(bars, index, period):
        return None
    a, c = bars[index - 2], bars[index]
    bullish = float(c["low"]) > float(a["high"])
    low = float(a["high"]) if bullish else float(c["high"])
    high = float(c["low"]) if bullish else float(a["low"])
    return {"id": d1_id("H4", c["time"], "FVG"),
            "type": "FVG", "tf": "H4", "direction": 1 if bullish else -1,
            "low": low, "high": high, "width": high - low,
            "formation": [int(a["time"]), int(bars[index - 1]["time"]), int(c["time"])],
            "confirm": int(c["time"]) + period,
            "knowable": int(c["time"]) + period}


def contact_bar(bars: List[dict], zone: dict, period: int = H4) -> Optional[dict]:
    """First CLOSED bar at/after confirmation overlapping the zone (boundary counts)."""
    for bar in bars:
        if int(bar["time"]) < int(zone["confirm"]):
            continue
        if float(bar["low"]) <= float(zone["high"]) and float(bar["high"]) >= float(zone["low"]):
            return bar
    return None


def active_at(zone: dict, visit_time: int, closes: List[tuple]) -> bool:
    """Active = confirmed before visit and not invalidated by a close beyond far edge."""
    if int(zone.get("knowable", 0)) > int(visit_time):
        return False
    far = zone.get("far", zone["low"] if zone.get("direction", 1) == 1 else zone["high"])
    for timestamp, close in closes:
        if int(timestamp) > int(visit_time):
            break
        if zone.get("direction", 1) == 1 and float(close) < float(far):
            return False
        if zone.get("direction", 1) == -1 and float(close) > float(far):
            return False
    return True


def overlap_with(zone: dict, d1_zones: List[dict], visit_time: int,
                 closes: List[tuple]) -> List[dict]:
    found = []
    for item in d1_zones:
        if not active_at(item, visit_time, closes):
            continue
        if float(zone["low"]) <= float(item["high"]) and float(zone["high"]) >= float(item["low"]):
            bounds = (max(float(zone["low"]), float(item["low"])),
                      min(float(zone["high"]), float(item["high"])))
            found.append({"id": item["id"], "type": item["type"],
                          "overlap_low": bounds[0], "overlap_high": bounds[1]})
    return found


def outcome_at(after: List[dict], zone: dict, period: int = H4,
               horizon: int = HORIZON) -> str:
    """Direction-aware, frozen precedence: INVALIDATION > DEEPER > REJECTION.

    `after` excludes the contact bar. Distance outward = half zone width from
    the approach-side edge. Ambiguous same-bar OHLC is reported separately.
    """
    chosen = sorted(after, key=lambda row: row["time"])[:horizon]
    if len(chosen) != horizon:
        return "INCOMPLETE"
    times = [int(row["time"]) for row in chosen]
    if any(right - left != period for left, right in zip(times, times[1:])):
        return "INCOMPLETE"
    low, high = float(zone["low"]), float(zone["high"])
    width = high - low
    half = 0.5 * width
    mid = low + half
    bull = zone.get("direction", 1) == 1
    for bar in chosen:
        outside_far = float(bar["low"]) < low if bull else float(bar["high"]) > high
        outside_away = float(bar["high"]) >= high + half if bull else float(bar["low"]) <= low - half
        if outside_far and outside_away:
            return "AMBIGUOUS"
    for bar in chosen:
        close = float(bar["close"])
        if (bull and close < low) or (not bull and close > high):
            return "INVALIDATION"
    for bar in chosen:
        close = float(bar["close"])
        if (bull and close < mid) or (not bull and close > mid):
            return "DEEPER_PENETRATION"
    for bar in chosen:
        close = float(bar["close"])
        if (bull and close >= high + half) or (not bull and close <= low - half):
            return "REJECTION"
    return "UNRESOLVED"
