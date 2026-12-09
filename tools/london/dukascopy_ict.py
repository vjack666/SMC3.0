"""Adapt verified Dukascopy bars to the pinned, observe-only ICT analyzer."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

from dukascopy_session import FRAMES, INSTRUMENTS

SCHEMA = "ict3-market-history-archive/1.0"
REQUIRED = {"time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close"}
DIGITS = {"UKOUSD": 3, "USOUSD": 3}
MAX_ENGINE_BARS = 551  # Matches ict.read_bars(BAR_COUNT + 1).


def _read_verified_archive(root: Path, symbol: str, frame: str, cutoff: int):
    root = Path(root).resolve()
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != SCHEMA:
        raise ValueError("DUKASCOPY_ARCHIVE_SCHEMA_INVALID")
    rows = {}
    cutoff_month = datetime.fromtimestamp(cutoff, timezone.utc).strftime("%Y/%m")
    partitions = [item for item in manifest.get("coverage", [])
                 if item.get("source") == "Dukascopy" and item.get("symbol") == symbol
                 and item.get("timeframe") == frame and item.get("partition") != "TOTAL"
                 and str(item.get("path", ""))[:7] <= cutoff_month]
    if not partitions:
        raise ValueError(f"DUKASCOPY_ARCHIVE_PARTITION_MISSING:{symbol}:{frame}")
    for entry in partitions:
        rel = Path(entry["path"])
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("DUKASCOPY_ARCHIVE_PATH_INVALID")
        path = (root / rel).resolve()
        if root not in path.parents:
            raise ValueError("DUKASCOPY_ARCHIVE_PATH_INVALID")
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != entry.get("sha256"):
            raise ValueError(f"DUKASCOPY_ARCHIVE_HASH_MISMATCH:{rel.as_posix()}")
        if entry.get("instrument") != INSTRUMENTS[symbol] or entry.get("timestamp_basis") != "UTC":
            raise ValueError(f"DUKASCOPY_ARCHIVE_PROVENANCE_MISMATCH:{rel.name}")
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if not REQUIRED.issubset(reader.fieldnames or ()):
                raise ValueError(f"DUKASCOPY_ARCHIVE_COLUMNS_INVALID:{rel.name}")
            part_count = 0
            for row in reader:
                opened = int(row["time_epoch"])
                if int(row["timestamp_ms"]) != opened * 1000:
                    raise ValueError("DUKASCOPY_ARCHIVE_TIMESTAMP_MISMATCH")
                if row["time_utc"] != datetime.fromtimestamp(opened, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"):
                    raise ValueError("DUKASCOPY_ARCHIVE_UTC_LABEL_MISMATCH")
                part_count += 1
                if opened > cutoff:
                    continue
                prices = tuple(float(row[key]) for key in ("open", "high", "low", "close"))
                o, high, low, close = prices
                if (not all(math.isfinite(value) for value in prices) or high < low
                        or high < max(o, close) or low > min(o, close)):
                    raise ValueError("DUKASCOPY_ARCHIVE_OHLC_INVALID")
                if opened % FRAMES[frame][1]:
                    raise ValueError("DUKASCOPY_ARCHIVE_FRAME_ALIGNMENT_INVALID")
                if opened in rows:
                    raise ValueError("DUKASCOPY_ARCHIVE_DUPLICATE_BAR")
                rows[opened] = (opened, *prices)
            if part_count != int(entry.get("rows", -1)):
                raise ValueError(f"DUKASCOPY_ARCHIVE_ROW_COUNT_MISMATCH:{rel.name}")
    return rows


def source_from_archive(root, symbol, session_bars, cutoff):
    """Return the `read_bars` tuple from verified archive + current UTC bars."""
    if symbol not in INSTRUMENTS or set(session_bars) != set(FRAMES):
        raise ValueError("unsupported Dukascopy ICT route")
    cutoff = int(cutoff)
    bars = {}
    for frame, session in session_bars.items():
        if session.frame != frame:
            raise ValueError("DUKASCOPY_SESSION_FRAME_MISMATCH")
        rows = _read_verified_archive(Path(root), symbol, frame, cutoff)
        session_opens = set()
        for row in session.opened:
            opened, o, high, low, close, _finalized = row
            if opened > cutoff:
                continue
            if int(opened) % FRAMES[frame][1] or int(opened) in session_opens:
                raise ValueError("DUKASCOPY_SESSION_ALIGNMENT_OR_DUPLICATE")
            session_opens.add(int(opened))
            values = tuple(float(value) for value in (o, high, low, close))
            if (not all(math.isfinite(value) for value in values) or high < low
                    or high < max(o, close) or low > min(o, close)):
                raise ValueError("DUKASCOPY_SESSION_OHLC_INVALID")
            rows[int(opened)] = (int(opened), *values)
        d1_boundary = None
        if frame == "D1" and not session.opened:
            # Dukascopy may return a headerless CSV while the UTC daily candle
            # is still forming. Use a timestamp-only marker so the pinned
            # reader excludes it as the final, unclosed row. Never retain the
            # archive's same-day OHLC: it may include prices after cutoff.
            d1_boundary = cutoff // FRAMES[frame][1] * FRAMES[frame][1]
            rows[d1_boundary] = (d1_boundary, 0.0, 0.0, 0.0, 0.0)
        ordered = tuple(rows[key] for key in sorted(rows))
        if len(ordered) < 40:
            raise ValueError(f"DUKASCOPY_HISTORY_INSUFFICIENT:{symbol}:{frame}:{len(ordered)}")
        # Never infer a final close from an archive-only last row.
        forming = [row for row in session.opened if not bool(row[5]) and int(row[0]) <= cutoff]
        if d1_boundary is not None:
            forming = [(d1_boundary, 0, 0, 0, 0, False)]
        if len(forming) != 1 or (session.opened and int(forming[0][0]) != int(session.opened[-1][0])):
            raise ValueError(f"DUKASCOPY_FORMING_BAR_UNAVAILABLE:{symbol}:{frame}")
        period = FRAMES[frame][1]
        if ordered[-1][0] > cutoff or ordered[-1][0] - ordered[-2][0] > period * 3:
            raise ValueError(f"DUKASCOPY_LATEST_BAR_STALE_OR_GAPPED:{symbol}:{frame}")
        bars[frame] = ordered[-MAX_ENGINE_BARS:]
    digits = DIGITS[symbol]
    spreads = ()
    return digits, 10 ** -digits, bars, spreads


def analyze_results(engine, archive_root, symbol, session_bars, cutoff):
    """Build the complete four-frame provider result using the pinned ICT engine."""
    if set(session_bars) != set(FRAMES):
        raise ValueError("DUKASCOPY_SESSION_PROFILE_INVALID")
    analyzer = getattr(engine.module, "analyze_bars", None)
    if not callable(analyzer):
        raise ValueError("ICT_ENGINE_EXTERNAL_BAR_API_MISSING")
    source = source_from_archive(archive_root, symbol, session_bars, cutoff)
    results = {}
    for frame in FRAMES:
        result = analyzer(symbol, frame, source, int(cutoff))
        if not isinstance(result, dict) or result.get("enabled") is not True:
            raise ValueError(f"DUKASCOPY_ICT_RESULT_INVALID:{symbol}:{frame}")
        result["provider"] = "Dukascopy"
        result["time_basis"] = "UTC (Dukascopy)"
        results[frame] = result
    return results
