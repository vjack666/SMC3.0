"""Strict, offline-testable reader for one Dukascopy session day.

The CLI interface and raw CSV parser intentionally match archive_two_years.py;
this module only reads the requested UTC day into a temporary directory and
never mutates or reconstructs the historical archive.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
from zoneinfo import ZoneInfo

UTC = timezone.utc
INSTRUMENTS = {"UKOUSD": "brentcmdusd", "USOUSD": "lightcmdusd"}
FRAMES = {"D1": ("d1", 86400), "H4": ("h4", 14400),
          "H1": ("h1", 3600), "M15": ("m15", 900)}
DUKASCOPY_HOURS_URL = "https://www.dukascopy.com/swiss/english/cfd/range-of-markets/"
DUKASCOPY_MARKET_TZ = ZoneInfo("Europe/Zurich")


def _summer_hours(day):
    """Select Dukascopy's published summer/winter UTC-hours column by date."""
    noon = datetime.combine(day, time(12), DUKASCOPY_MARKET_TZ)
    return bool(noon.dst())


def _scheduled_open_utc(symbol, day):
    """Known oil CFD opening times from Dukascopy's published schedule."""
    summer = _summer_hours(day)
    if symbol == "UKOUSD":
        if day.weekday() == 6:  # Brent trades Monday-Friday; Sunday has no session.
            return None
        if day.weekday() == 0:
            return time(0 if summer else 1)
    elif symbol == "USOUSD" and day.weekday() == 6:
        return time(22 if summer else 23)
    return None


@dataclass(frozen=True)
class SessionBars:
    frame: str
    closed: tuple
    opened: tuple
    raw_path: str | None = None
    raw_sha256: str | None = None
    raw_bytes: int | None = None
    price_digits: int = 0
    fetched_at_utc: str | None = None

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


def _validate_rows(raw, frame, cutoff):
    period = FRAMES[frame][1]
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
    return SessionBars(frame, tuple(closed_rows), tuple(opened_rows))


def parse_raw(path, frame, cutoff):
    if frame not in FRAMES:
        raise ValueError(f"unsupported frame: {frame}")
    period = FRAMES[frame][1]
    raw = []
    price_digits = 0
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"timestamp", "open", "high", "low", "close"}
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
            price_digits = max(price_digits, *(max(0, -Decimal(row[key]).as_tuple().exponent)
                                               for key in ("open", "high", "low", "close")))
            values = tuple(float(row[key]) for key in ("open", "high", "low", "close"))
            o, h, low, close = values
            if (not all(math.isfinite(value) for value in values) or h < low
                    or h < max(o, close) or low > min(o, close)):
                raise ValueError(f"invalid OHLC candle at {opened}")
            raw.append((opened, *values))
    parsed = _validate_rows(raw, frame, cutoff)
    return SessionBars(parsed.frame, parsed.closed, parsed.opened, price_digits=price_digits)


def parse_archive(path, frame, cutoff, *, with_precision=False, with_count=False):
    """Read one already-downloaded archive chunk; timestamps remain UTC."""
    if frame not in FRAMES:
        raise ValueError(f"unsupported frame: {frame}")
    raw = []
    price_digits = 0
    total_rows = 0
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"time_epoch", "timestamp_ms", "time_utc", "open", "high", "low", "close"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("Dukascopy archive CSV schema mismatch")
        for row in reader:
            opened = int(row["time_epoch"])
            if int(row["timestamp_ms"]) != opened * 1000:
                raise ValueError("Dukascopy archive epoch mismatch")
            try:
                utc_text = datetime.fromisoformat(row["time_utc"].replace("Z", "+00:00"))
            except (TypeError, ValueError) as exc:
                raise ValueError("Dukascopy archive UTC timestamp is invalid") from exc
            if utc_text.tzinfo is None or int(utc_text.timestamp()) != opened:
                raise ValueError("Dukascopy archive UTC/epoch mismatch")
            total_rows += 1
            if opened > int(cutoff):
                continue
            price_digits = max(price_digits, *(max(0, -Decimal(row[key]).as_tuple().exponent)
                                               for key in ("open", "high", "low", "close")))
            values = tuple(float(row[key]) for key in ("open", "high", "low", "close"))
            o, high, low, close = values
            if (not all(math.isfinite(value) for value in values) or high < low
                    or high < max(o, close) or low > min(o, close)):
                raise ValueError(f"invalid OHLC candle at {opened}")
            raw.append((opened, *values))
    if with_precision and with_count:
        return raw, price_digits, total_rows
    if with_precision:
        return raw, price_digits
    return raw


def load_archive_history(root, symbol, frame, cutoff, *, manifest_name="manifest.json"):
    """Load and hash-check the approved local two-year archive without downloading it."""
    if symbol not in INSTRUMENTS or frame not in FRAMES:
        raise ValueError("unsupported Dukascopy archive route")
    root = Path(root).resolve()
    manifest_path = root / manifest_name
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw.decode("utf-8"))
    manifest_sha256 = hashlib.sha256(manifest_raw).hexdigest()
    chunks = [row for row in manifest.get("coverage", [])
              if row.get("source") == "Dukascopy" and row.get("symbol") == symbol
              and row.get("timeframe") == frame and row.get("partition") != "TOTAL"]
    if not chunks:
        raise ValueError(f"Dukascopy archive series missing: {symbol}/{frame}")
    by_open = {}
    price_digits = 0
    verified_chunks = []
    for item in chunks:
        rel = Path(item["path"])
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("Dukascopy archive manifest path is unsafe")
        path = root / rel
        raw_bytes = path.read_bytes()
        digest = hashlib.sha256(raw_bytes).hexdigest()
        if digest != item.get("sha256"):
            raise ValueError(f"Dukascopy archive hash mismatch: {rel.as_posix()}")
        rows, chunk_digits, total_rows = parse_archive(
            path, frame, cutoff, with_precision=True, with_count=True)
        price_digits = max(price_digits, chunk_digits)
        if total_rows != item.get("rows"):
            raise ValueError(f"Dukascopy archive row count mismatch: {rel.as_posix()}")
        verified_chunks.append({"path": rel.as_posix(), "sha256": digest,
                                "bytes": len(raw_bytes), "rows": total_rows})
        for row in rows:
            if row[0] > int(cutoff):
                continue
            prior = by_open.get(row[0])
            if prior is not None and prior != row:
                raise ValueError(f"conflicting Dukascopy archive candle: {row[0]}")
            by_open[row[0]] = row
    history = [row for _, row in sorted(by_open.items())]
    return history, verified_chunks, price_digits, manifest_sha256


def merge_history_and_live(history, live, frame, cutoff, *, prefer_live=False):
    """Merge UTC rows, rejecting revisions or duplicate provider timestamps."""
    by_open = {int(row[0]): tuple(row[:5]) for row in history if int(row[0]) <= int(cutoff)}
    for row in live:
        normalized = tuple(row[:5])
        opened = int(normalized[0])
        if opened > int(cutoff):
            continue
        prior = by_open.get(opened)
        if prior is not None and prior != normalized and not prefer_live:
            raise ValueError(f"Dukascopy archive/live candle conflict at {opened}")
        by_open[opened] = normalized
    return _validate_rows([by_open[key] for key in sorted(by_open)], frame, cutoff)


def capture_series(archive_root, symbol, frame, day, cutoff, *, capture_dir,
                   fetcher=None):
    """Combine verified local warm-up history with provider bytes for yesterday/today."""
    fetcher = fetcher or fetch_day
    history, archive_proof, price_digits, archive_manifest_sha256 = load_archive_history(
        archive_root, symbol, frame, cutoff)
    utc_days = (day - timedelta(days=1), day)
    fetched, raw_proof, scheduled_closed_days = [], [], []
    for utc_day in utc_days:
        # Saturday is closed. Sunday is included because the approved oil feed
        # can reopen late Sunday UTC before Monday's London/New York sessions.
        if utc_day.weekday() == 5:
            continue
        if symbol == "UKOUSD" and utc_day.weekday() == 6:
            # Brent's published CFD hours are Monday-Friday. Do not ask the
            # provider for an impossible Sunday file and mistake its absence
            # for feed failure or closure evidence.
            scheduled_closed_days.append({
                "utc_date": utc_day.isoformat(),
                "provider": "Dukascopy",
                "instrument": INSTRUMENTS[symbol],
                "status": "SCHEDULED_CLOSED",
                "basis": "published market hours; no bar-file inference",
                "hours_source": DUKASCOPY_HOURS_URL,
            })
            continue
        session_bars = fetcher(symbol, frame, utc_day, cutoff_epoch=cutoff,
                               capture_dir=capture_dir)
        if frame == "M15" and ((symbol == "USOUSD" and utc_day.weekday() == 6)
                               or (symbol == "UKOUSD" and utc_day.weekday() == 0)):
            open_time = _scheduled_open_utc(symbol, utc_day)
            expected_open = int(datetime.combine(utc_day, open_time, UTC).timestamp())
            if not any(int(row[0]) == expected_open for row in session_bars.opened):
                raise RuntimeError(
                    f"Dukascopy scheduled M15 open missing for {symbol} on {utc_day}: "
                    f"expected {datetime.fromtimestamp(expected_open, UTC).isoformat()}"
                )
        fetched.extend(tuple(row[:5]) for row in session_bars.opened)
        price_digits = max(price_digits, session_bars.price_digits)
        raw_proof.append({
            "utc_date": utc_day.isoformat(),
            "path": session_bars.raw_path,
            "sha256": session_bars.raw_sha256,
            "bytes": session_bars.raw_bytes,
            "fetched_at_utc": session_bars.fetched_at_utc,
            "opened_bars": len(session_bars.opened),
            "closed_bars": len(session_bars.closed),
            "latest_open_epoch": session_bars.opened[-1][0] if session_bars.opened else None,
        })
    archive_by_open = {int(row[0]): tuple(row[:5]) for row in history}
    revisions = []
    for row in fetched:
        opened = int(row[0])
        prior = archive_by_open.get(opened)
        current = tuple(row[:5])
        if prior is not None and prior != current:
            revisions.append({
                "open_epoch": opened,
                "archive_bar_sha256": hashlib.sha256(
                    json.dumps(prior, separators=(",", ":")).encode("ascii")).hexdigest(),
                "live_bar_sha256": hashlib.sha256(
                    json.dumps(current, separators=(",", ":")).encode("ascii")).hexdigest(),
            })
    merged = merge_history_and_live(history, fetched, frame, cutoff, prefer_live=True)
    return merged, {"archive_manifest_sha256": archive_manifest_sha256,
                    "archive_chunks": archive_proof, "live_files": raw_proof,
                    "scheduled_closed_days": scheduled_closed_days,
                    "archive_live_revisions": revisions,
                    "history_bars_used": len(merged.closed),
                    "last_open_epoch": merged.opened[-1][0] if merged.opened else None,
                    "price_digits": price_digits}


def fetch_day(symbol, frame, day, *, runner=subprocess.run, npx=None, cutoff_epoch=None,
              capture_dir=None):
    """Fetch a single UTC session date. `runner` is injectable; tests never use network."""
    npx = npx or shutil.which("npx.cmd") or "npx.cmd"
    cutoff = (int(datetime.combine(day + timedelta(days=1), time.min, UTC).timestamp())
              if cutoff_epoch is None else int(cutoff_epoch))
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
        raw_path = paths[0]
        raw_bytes = raw_path.read_bytes()
        raw_hash = hashlib.sha256(raw_bytes).hexdigest()
        fetched_at_utc = datetime.now(UTC).isoformat()
        saved_path = None
        if capture_dir is not None:
            capture_root = Path(capture_dir)
            capture_root.mkdir(parents=True, exist_ok=True)
            saved = capture_root / f"{symbol}_{frame}_{day.isoformat()}.csv"
            try:
                with saved.open("xb") as output:
                    output.write(raw_bytes)
            except FileExistsError:
                if hashlib.sha256(saved.read_bytes()).hexdigest() != raw_hash:
                    raise RuntimeError("Dukascopy capture path already contains different provider bytes")
            saved_path = str(saved)
        if not raw_bytes and frame == "D1":
            return SessionBars(frame, (), (), saved_path, raw_hash, 0, 0, fetched_at_utc)
        parsed = parse_raw(raw_path, frame, cutoff)
        start = int(datetime.combine(day, time.min, UTC).timestamp())
        opened = tuple(row for row in parsed.opened if start <= row[0] <= cutoff)
        closed = tuple(row for row in parsed.closed if start <= row[0] < cutoff)
        return SessionBars(frame, closed, opened, saved_path, raw_hash, len(raw_bytes),
                           parsed.price_digits, fetched_at_utc)
