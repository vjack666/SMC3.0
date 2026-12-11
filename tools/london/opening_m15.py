"""Verify the two closed London opening M15 bars for an 08:30 cutoff."""
from datetime import datetime, timezone
from math import isfinite

PERIOD = 900
FIELDS = ("open", "high", "low", "close")


def valid_ohlc(row):
    try:
        o, h, l, c = (row[key] for key in FIELDS)
        return (all(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and isfinite(value) for value in (o, h, l, c))
                and l <= min(o, c) <= max(o, c) <= h)
    except (TypeError, KeyError):
        return False


def label(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat().replace("+00:00", "Z")


def collect(mt5, symbol, cutoff, offset, observed_at):
    if observed_at < cutoff:
        return {"status": "MISSING", "reason": "BEFORE_CUTOFF", "bars": []}
    try:
        rows = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 1, 512)
        if rows is None:
            raise ValueError("missing rates")
        wanted = (cutoff - 2 * PERIOD, cutoff - PERIOD)
        by_open = {opened: [] for opened in wanted}
        for row in rows:
            opened = int(row["time"]) - offset
            if opened in by_open:
                bar = {"open_utc_epoch": opened, "close_utc_epoch": opened + PERIOD,
                       "open_utc": label(opened), "close_utc": label(opened + PERIOD),
                       "finalized": True}
                bar.update({key: float(row[key]) for key in FIELDS})
                by_open[opened].append(bar)
        for index, opened in enumerate(wanted, 1):
            bars = by_open[opened]
            if len(bars) != 1:
                reason = "MISSING_M15_" if not bars else "DUPLICATE_M15_"
                return {"status": "MISSING", "reason": reason + str(index), "bars": []}
            if not valid_ohlc(bars[0]):
                return {"status": "MISSING", "reason": "INVALID_OHLC_M15_" + str(index), "bars": []}
        return {"status": "VERIFIED", "bars": [by_open[opened][0] for opened in wanted]}
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RuntimeError):
        return {"status": "MISSING", "reason": "MT5_READ_FAILED", "bars": []}


def proof_valid(proof, cutoff):
    if not isinstance(proof, dict) or proof.get("status") != "VERIFIED":
        return False
    bars = proof.get("bars")
    if not isinstance(bars, list) or len(bars) != 2:
        return False
    return all(isinstance(bar, dict) and bar.get("finalized") is True
               and bar.get("open_utc_epoch") == opened
               and bar.get("close_utc_epoch") == opened + PERIOD
               and bar.get("open_utc") == label(opened)
               and bar.get("close_utc") == label(opened + PERIOD)
               and valid_ohlc(bar)
               for bar, opened in zip(bars, (cutoff - 2 * PERIOD, cutoff - PERIOD)))
