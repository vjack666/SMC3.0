"""Strict, offline-testable reader for one Dukascopy session day.

The CLI interface and raw CSV parser intentionally match archive_two_years.py;
this module only reads the requested UTC day into a temporary directory and
never mutates or reconstructs the historical archive.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

UTC = timezone.utc
INSTRUMENTS = {"UKOUSD": "brentcmdusd", "USOUSD": "lightcmdusd"}
FRAMES = {"D1": ("d1", 86400), "H4": ("h4", 14400),
          "H1": ("h1", 3600), "M15": ("m15", 900)}


@dataclass(frozen=True)
class SessionBars:
    frame: str
    closed: tuple
    opened: tuple

    def opening_bar(self, opened):
        matches = [bar for bar in self.opened if bar[0] == int(opened)]
        if len(matches) != 1:
            raise ValueError(f"missing or duplicate opening candle: {opened}")
        start, o, h, low, close, finalized = matches[0]
        return {"open_utc_epoch": start, "close_utc_epoch": start + FRAMES[self.frame][1],
                "open": o, "high": h, "low": low, "close": close,
                "finalized": finalized}

    def require_openings(self, openings):
        return [self.opening_bar(opened) for opened in openings]


def command(symbol, frame, day, npx="npx.cmd", output_dir=None):
    if symbol not in INSTRUMENTS or frame not in FRAMES:
        raise ValueError("unsupported Dukascopy session route")
    if output_dir is None:
        raise ValueError("output_dir is required")
    following = day + timedelta(days=1)
    return [npx, "--yes", "dukascopy-node@1.52.0", "-i", INSTRUMENTS[symbol],
            "-from", day.isoformat(), "-to", following.isoformat(), "-t",
            FRAMES[frame][0], "-f", "csv", "-dir", str(output_dir), "--cache",
            "--retries", "0", "--no-fail-after-retries", "--batch-size", "10"]


def parse_raw(path, frame, cutoff, *, allow_empty=False):
    if frame not in FRAMES:
        raise ValueError(f"unsupported frame: {frame}")
    period = FRAMES[frame][1]
    raw = []
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"timestamp", "open", "high", "low", "close"}
        if not (reader.fieldnames or ()) and allow_empty:
            return SessionBars(frame, (), ())
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("Dukascopy CSV schema mismatch")
        for row in reader:
            ms = int(row["timestamp"])
            if ms % 1000:
                raise ValueError("Dukascopy timestamp must be whole-second UTC")
            opened = ms // 1000
            # Provider CLI returns a whole date. Keep the session cutoff causal;
            # later rows are never admitted into this evidence object.
            if opened > int(cutoff):
                continue
            values = tuple(float(row[key]) for key in ("open", "high", "low", "close"))
            o, h, low, close = values
            if (not all(math.isfinite(value) for value in values) or h < low
                    or h < max(o, close) or low > min(o, close)):
                raise ValueError(f"invalid OHLC candle at {opened}")
            raw.append((opened, *values))
    starts = [row[0] for row in raw]
    if starts != sorted(starts):
        raise ValueError("Dukascopy timestamps out of order")
    if len(starts) != len(set(starts)):
        raise ValueError("duplicate Dukascopy timestamps")
    if any(start % period for start in starts):
        raise ValueError("Dukascopy candle is not aligned to UTC frame")
    opened_rows, closed_rows = [], []
    for index, row in enumerate(raw):
        start = row[0]
        successor = raw[index + 1][0] if index + 1 < len(raw) else None
        finalized = start + period <= int(cutoff) and (successor is None or successor >= start + period)
        opened_rows.append((*row, finalized))
        if finalized:
            closed_rows.append(row)
    if not opened_rows and not allow_empty:
        raise ValueError("Dukascopy CSV contains no bars")
    return SessionBars(frame, tuple(closed_rows), tuple(opened_rows))


def fetch_day(symbol, frame, day, *, cutoff=None, allow_empty=False, runner=subprocess.run, npx=None):
    """Fetch a UTC date but admit bars only through the requested causal cutoff."""
    npx = npx or shutil.which("npx.cmd") or "npx.cmd"
    day_start = int(datetime.combine(day, time.min, UTC).timestamp())
    day_end = int(datetime.combine(day + timedelta(days=1), time.min, UTC).timestamp())
    cutoff = int(cutoff) if cutoff is not None else day_end
    if not day_start <= cutoff <= day_end:
        raise ValueError("session cutoff must fall inside the requested UTC date")
    with tempfile.TemporaryDirectory(prefix="ict3-duka-session-") as temp:
        proc = runner(command(symbol, frame, day, npx, temp), capture_output=True,
                      text=True, timeout=900, shell=False)
        if proc.returncode:
            detail = (proc.stderr or proc.stdout or "provider returned failure")[-800:]
            raise RuntimeError(f"Dukascopy provider failed: {detail}")
        pattern = f"{INSTRUMENTS[symbol]}-{FRAMES[frame][0]}-bid-*.csv"
        paths = list(Path(temp).glob(pattern))
        if len(paths) != 1:
            raise RuntimeError(f"Dukascopy provider returned {len(paths)} matching files")
        parsed = parse_raw(paths[0], frame, cutoff, allow_empty=allow_empty)
        start = int(datetime.combine(day, time.min, UTC).timestamp())
        opened = tuple(row for row in parsed.opened if start <= row[0] <= cutoff)
        closed = tuple(row for row in parsed.closed if start <= row[0] < cutoff)
        return SessionBars(frame, closed, opened)
