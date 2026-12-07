"""Exact, closed London opening candles, independent of generic freshness."""
from datetime import datetime, timezone
from math import isfinite

PERIOD = 900
FIELDS = ("open", "high", "low", "close")

def valid_ohlc(row):
    try:
        o, h, l, c = (row[k] for k in FIELDS)
        return all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)
                   for v in (o, h, l, c)) and l <= min(o, c) <= max(o, c) <= h
    except (TypeError, KeyError):
        return False

def label(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat().replace("+00:00", "Z")

def collect(mt5, symbol, cutoff, offset, observed_at):
    """Read position >=1 only: MT5 position zero is not finalized."""
    if observed_at < cutoff:
        return {"status": "MISSING", "reason": "BEFORE_CUTOFF", "bars": []}
    try:
        rows = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 1, 512)
        if rows is None:
            raise ValueError("missing rates")
        wanted = [cutoff - 2 * PERIOD, cutoff - PERIOD]
        by_open = {o: [] for o in wanted}
        for row in rows:
            opened = int(row["time"]) - offset
            if opened in by_open:
                bar = dict(open_utc_epoch=opened, close_utc_epoch=opened+PERIOD,
                           open_utc=label(opened), close_utc=label(opened+PERIOD), finalized=True)
                bar.update({k: float(row[k]) for k in FIELDS})
                by_open[opened].append(bar)
        for i, opened in enumerate(wanted, 1):
            got = by_open[opened]
            if len(got) != 1:
                reason = "MISSING_M15_" if not got else "DUPLICATE_M15_"
                return {"status": "MISSING", "reason": reason+str(i), "bars": []}
            if not valid_ohlc(got[0]):
                return {"status": "MISSING", "reason": "INVALID_OHLC_M15_"+str(i), "bars": []}
        return {"status": "VERIFIED", "bars": [by_open[o][0] for o in wanted]}
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RuntimeError):
        return {"status": "MISSING", "reason": "MT5_READ_FAILED", "bars": []}

def proof_valid(proof, cutoff):
    if not isinstance(proof, dict) or proof.get("status") != "VERIFIED":
        return False
    bars = proof.get("bars")
    if not isinstance(bars, list) or len(bars) != 2:
        return False
    return all(isinstance(b, dict) and b.get("finalized") is True
               and b.get("open_utc_epoch") == o and b.get("close_utc_epoch") == o+PERIOD
               and b.get("open_utc") == label(o) and b.get("close_utc") == label(o+PERIOD)
               and valid_ohlc(b) for b, o in zip(bars, (cutoff-2*PERIOD, cutoff-PERIOD)))
