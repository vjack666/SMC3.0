"""Shared contract and frozen classifications for the London→NY replay."""
from datetime import datetime, time, timezone
from hashlib import sha256
from zoneinfo import ZoneInfo

M15 = 900
FIRST_HOUR_BARS = 4
EU_ECUADOR = "America/Guayaquil"


def london_ny_cutoffs(day):
    """08:00 local opens for London and New York, DST-aware, as UTC datetimes."""
    london = datetime.combine(day, time(8), ZoneInfo("Europe/London")).astimezone(timezone.utc)
    new_york = datetime.combine(day, time(8), ZoneInfo("America/New_York")).astimezone(timezone.utc)
    return {
        "date": day.isoformat(),
        "london_open_local": "08:00 Europe/London",
        "ny_open_local": "08:00 America/New_York",
        "london_open_utc": london,
        "ny_open_utc": new_york,
        "london_cutoff_utc": london,
        "ny_cutoff_utc": new_york,
        "ecuador": EU_ECUADOR,
    }


def first_closed_bar(bars, open_time, cutoff=None):
    """First bar strictly after the opening candle (no look-ahead)."""
    return next((bar for bar in sorted(bars, key=lambda row: row["time"])
                 if int(bar["time"]) > int(open_time)), None)


def zone_id(tf, formation, kind, direction, low, high):
    raw = f"{tf}|{int(formation)}|{kind}|{direction}|{low}|{high}"
    return "z_" + sha256(raw.encode("utf-8")).hexdigest()[:12]


def classify_close(close, box_low, box_high, fvg=None):
    close = float(close)
    box = ("ABOVE_BOX" if close > float(box_high)
           else "BELOW_BOX" if close < float(box_low) else "INSIDE_BOX")
    relation = "NOT_AVAILABLE"
    if fvg:
        low, high = float(fvg["low"]), float(fvg["high"])
        relation = ("ABOVE_FVG" if close > high else "BELOW_FVG" if close < low
                    else "INSIDE_FVG")
    return {"box": box, "fvg": relation}


def classify_fvg_visit(price, zone):
    low, high = float(zone["low"]), float(zone["high"])
    outward = high - low
    price = float(price)
    if zone.get("direction", 1) == 1:
        if price > high + outward:
            return "NO_TOUCH"
        if price > high:
            return "REJECTION"
        if price >= low:
            return "PENETRATION"
        return "INVALIDATION"
    if price < low - outward:
        return "NO_TOUCH"
    if price < low + outward:
        return "REJECTION"
    if price <= high:
        return "PENETRATION"
    return "INVALIDATION"


def is_ambiguous(bar, zone):
    low, high = float(zone["low"]), float(zone["high"])
    return float(bar["low"]) < low and float(bar["high"]) > high


def retest_detected(bars, level, break_time, after_times=None):
    break_bar = next((bar for bar in bars if int(bar["time"]) == int(break_time)), None)
    if break_bar is None:
        return False
    side = -1 if float(break_bar["close"]) < float(level) else 1
    for bar in sorted(bars, key=lambda row: row["time"]):
        if int(bar["time"]) <= int(break_time):
            continue
        if float(bar["low"]) <= float(level) <= float(bar["high"]):
            close = float(bar["close"])
            if (side < 0 and close < float(level)) or (side > 0 and close > float(level)):
                return True
    return False


def sustained_or_reversed(london, closes, fvg_low, fvg_high):
    closes = [float(value) for value in closes]
    if not closes:
        return "UNAVAILABLE"
    low, high = float(fvg_low), float(fvg_high)
    bull = london.get("direction", 1) == 1
    if bull:
        if any(close < low for close in closes):
            return "REVERSED"
        if all(close > high for close in closes):
            return "SUSTAINED"
    else:
        if any(close > high for close in closes):
            return "REVERSED"
        if all(close < low for close in closes):
            return "SUSTAINED"
    return "RANGE"
