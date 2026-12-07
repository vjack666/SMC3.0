"""Pure labeling core for the NY opening-range EUR/CAD backtest.

No MT5, no clock, no network. All bars use REAL UTC epoch seconds in the
`time` field; broker offsets are converted by the caller at acquisition time.
The NY box is the first M15 candle from 08:00 America/New_York.
"""
import math
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

BAR15 = 900
BAR5 = 300
NY_TZ = ZoneInfo("America/New_York")


def ny_open_utc(day):
    """08:00 New York time for a date, DST-aware, as real UTC epoch."""
    if isinstance(day, str):
        day = date.fromisoformat(day)
    local = datetime.combine(day, time(8), NY_TZ)
    return int(local.astimezone(timezone.utc).timestamp())


def box_from_m15(bars, open_utc, broker_offset=7200):
    """Freeze high/low from the single opening M15 candle wick."""
    candle = next((b for b in bars if int(b["time"]) == int(open_utc)), None)
    if candle is None:
        return None
    opened = int(open_utc)
    session_end = ((opened + int(broker_offset)) // 86400 + 1) * 86400 - int(broker_offset)
    return {"open": opened, "close": opened + BAR15,
            "high": float(candle["high"]), "low": float(candle["low"]),
            "mid": (float(candle["high"]) + float(candle["low"])) / 2,
            "session_end": session_end,
            "body": float(candle["close"]) - float(candle["open"])}


def first_touch_from_below(bars, box, session_end=None):
    """First closed M15 after the box with open below high and wick at/above it."""
    end = session_end if session_end is not None else box["session_end"]
    for candle in bars:
        t = int(candle["time"])
        if t < box["close"] or t >= end:
            continue
        if float(candle["open"]) < box["high"] and float(candle["high"]) >= box["high"]:
            return candle
    return None


def label_window(closes, high, midpoint):
    """Frozen labels from the four M15 closes after decision A."""
    if len(closes) != 4:
        return "INCOMPLETE", False
    values = [float(value) for value in closes]
    for left, right in zip(values, values[1:]):
        if left > high and right > high:
            return "BREAK", True
    if any(value <= midpoint for value in values):
        return "REJECTION", True
    return "LATERAL", True


def wilson(k, n, z=1.96):
    if n <= 0:
        return (None, None)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def overshoot_and_setback(touch, box):
    width = box["high"] - box["low"]
    if width <= 0:
        return None, None
    return ((float(touch["high"]) - box["high"]) / width,
            (float(touch["close"]) - box["high"]) / width)


def approach_body_ratios(bars, touch_time, count=3):
    """Signed (close-open)/(high-low) of closed approach candles before A."""
    prior = [bar for bar in bars if int(bar["time"]) < int(touch_time)][-count:]
    ratios = []
    for bar in prior:
        span = float(bar["high"]) - float(bar["low"])
        if span <= 0:
            continue
        signed = (float(bar["close"]) - float(bar["open"])) / span
        ratios.append(round(signed, 6))
    return ratios


def forward_hour_from_a(m5_bars, decision_time, high, hours=1):
    """Unconditional same-elapsed-hour reference, independent of decision B."""
    start = int(decision_time)
    span = int(hours * 3600)
    after = [bar for bar in m5_bars if start < int(bar["time"]) <= start + span]
    return {"complete": len(after) == hours * 12,
            "reclaimed_high": any(float(bar["close"]) > float(high) for bar in after)}


def decision_b(m5_bars, decision_time, swing_low, high, window=3, forward=12):
    """First closed M5 within 15 min that breaks below the prior swing low.

    `forward` M5 bars after B are a SEPARATE horizon; nothing here is fed back
    into the A labels.
    """
    start = int(decision_time)
    within = [bar for bar in m5_bars if start < int(bar["time"]) <= start + 15 * 60]
    within = sorted(within, key=lambda row: row["time"])[:window]
    event = next((bar for bar in within if float(bar["close"]) < float(swing_low)), None)
    if event is None:
        return {"occurred": False, "time": None, "forward_hours": forward * BAR5 / 3600,
                "reclaimed_high": None, "forward_complete": False}
    after = [bar for bar in m5_bars if event["time"] < int(bar["time"])
             <= event["time"] + forward * BAR5]
    complete = len(after) == forward
    return {"occurred": True, "time": int(event["time"]),
            "forward_hours": forward * BAR5 / 3600,
            "reclaimed_high": any(float(bar["close"]) > float(high) for bar in after),
            "forward_complete": complete}
