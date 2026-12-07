"""Pure causal core for v5 Phase 1 D1/H4 zone visits. No MT5, no clock, no IO."""
from typing import Dict, List, Optional

SWING_D1_LOOKBACK = 30
SWING_H4_LOOKBACK = 20
D1 = 86400
H4 = 14400


def knowable_at(kind: str, formation_time: int, tf: str = "D1") -> int:
    """First instant the level/zone was knowable from closed bars only."""
    period = D1 if tf == "D1" else H4
    if kind.startswith("SWING"):
        lookback = SWING_D1_LOOKBACK if tf == "D1" else SWING_H4_LOOKBACK
        return int(formation_time) + lookback * period
    return int(formation_time) + period


def first_visit(bars: List[dict], zone: Dict, period: int) -> Optional[dict]:
    for bar in bars:
        if int(bar["time"]) <= int(zone["knowable"]):
            continue
        if float(bar["low"]) <= float(zone["high"]) and float(bar["high"]) >= float(zone["low"]):
            return bar
    return None


def classify_fill(zone: Dict, bars: List[dict]) -> str:
    """intact/partial/filled using the far edge of the zone."""
    low, high = float(zone["low"]), float(zone["high"])
    for bar in bars:
        partial_line = low + 0.25 * (high - low)
        if zone.get("direction", 1) == 1:
            if float(bar["low"]) <= low:
                return "FILLED"
            if float(bar["low"]) <= partial_line:
                return "PARTIAL"
        else:
            if float(bar["high"]) >= high:
                return "FILLED"
            if float(bar["high"]) >= high - 0.25 * (high - low):
                return "PARTIAL"
    return "INTACT"


def window_ok(bars: List[dict], visit_time: int, window: int, period: int) -> bool:
    chosen = [bar for bar in bars
              if int(visit_time) < int(bar["time"]) <= int(visit_time) + window * period]
    return len(chosen) == window


def reaction_label(bars: List[dict], visit_time: int, zone: Dict,
                   window: int = 3, period: int = D1) -> str:
    if not window_ok(bars, visit_time, window, period):
        return "INCOMPLETE"
    low, high = float(zone["low"]), float(zone["high"])
    width = high - low
    chosen = [bar for bar in bars
              if int(visit_time) < int(bar["time"]) <= int(visit_time) + window * period]
    for bar in chosen:
        close = float(bar["close"])
        if zone.get("direction", 1) == 1 and close <= low + 0.5 * width:
            return "REACTION"
        if zone.get("direction", 1) == -1 and close >= high - 0.5 * width:
            return "REACTION"
    return "NO_REACTION"
