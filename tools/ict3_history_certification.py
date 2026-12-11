"""Offline, segment-level certification helpers for the ICT3 history archive.

This module deliberately has no MT5, HTTP, download, or provider client imports.
It classifies supplied evidence; it does not infer calendars or historical offsets.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil


PERIOD_SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
ACCEPTED = "ACCEPTED"
REVIEW_REQUIRED = "REVIEW_REQUIRED"
REJECTED = "REJECTED"


@dataclass(frozen=True)
class VersionedCalendar:
    provider: str
    symbol: str
    contract: str
    timeframe: str
    version: str
    start_epoch: int
    end_epoch: int
    expected_opens: tuple[int, ...]
    closed_intervals: tuple[tuple[int, int, str], ...] = ()

    def valid_for(self, provider: str, symbol: str, contract: str, timeframe: str,
                  start_epoch: int, end_epoch: int) -> bool:
        return (
            self.provider == provider and self.symbol == symbol
            and self.contract == contract and self.timeframe == timeframe
            and bool(self.version) and self.start_epoch <= start_epoch
            and end_epoch <= self.end_epoch and end_epoch > start_epoch
            and tuple(sorted(set(self.expected_opens))) == self.expected_opens
            and all(self.start_epoch <= stamp < self.end_epoch for stamp in self.expected_opens)
            and tuple(sorted(self.closed_intervals)) == self.closed_intervals
            and all(self.start_epoch <= left < right <= self.end_epoch and reason.strip()
                    for left, right, reason in self.closed_intervals)
        )

    def explains_closure(self, start_epoch: int, end_epoch: int) -> bool:
        cursor = start_epoch
        for left, right, _reason in self.closed_intervals:
            if right <= cursor:
                continue
            if left > cursor:
                return False
            cursor = max(cursor, right)
            if cursor >= end_epoch:
                return True
        return cursor >= end_epoch


@dataclass(frozen=True)
class OffsetWindow:
    start_wall_epoch: int
    end_wall_epoch: int
    offset_seconds: int


@dataclass(frozen=True)
class VersionedOffsetMap:
    broker: str
    version: str
    windows: tuple[OffsetWindow, ...]

    def offset_for(self, wall_epoch: int) -> int | None:
        matches = [w.offset_seconds for w in self.windows
                   if w.start_wall_epoch <= wall_epoch < w.end_wall_epoch]
        return matches[0] if len(matches) == 1 else None


def broker_wall_to_utc(timestamp: str, offset_map: VersionedOffsetMap | None) -> dict:
    """Convert one naive broker-clock timestamp only under a covering dated map."""
    try:
        wall = datetime.fromisoformat(timestamp)
        if wall.tzinfo is not None:
            raise ValueError("timestamp must be a naive broker wall-clock value")
    except ValueError as exc:
        return {"status": REVIEW_REQUIRED, "utc": None, "reason": str(exc)}
    wall_epoch = int(wall.replace(tzinfo=timezone.utc).timestamp())
    if offset_map is None or not offset_map.version or not offset_map.broker:
        return {"status": REVIEW_REQUIRED, "utc": None, "reason": "dated offset map unavailable"}
    offset = offset_map.offset_for(wall_epoch)
    if offset is None:
        return {"status": REVIEW_REQUIRED, "utc": None, "reason": "no unique dated offset window"}
    utc = datetime.fromtimestamp(wall_epoch - offset, timezone.utc)
    return {"status": ACCEPTED, "utc": utc.isoformat().replace("+00:00", "Z"),
            "offset_seconds": offset, "offset_map_version": offset_map.version}


def classify_interval(*, provider: str, symbol: str, contract: str, timeframe: str,
                      previous_open: int, current_open: int, calendar: VersionedCalendar | None,
                      trusted_baseline: bool, source_identity_verified: bool,
                      bar_closed_at_cutoff: bool, historical_offset_proven: bool = False,
                      requires_utc: bool = True) -> dict:
    """Classify the interval between two observed bars without filling missing bars."""
    period = PERIOD_SECONDS.get(timeframe)
    if period is None:
        return {"status": REJECTED, "reason": "unsupported timeframe"}
    if current_open <= previous_open:
        return {"status": REJECTED, "reason": "non-monotonic or duplicate timestamps"}
    if not bar_closed_at_cutoff:
        return {"status": REJECTED, "reason": "bar was not closed at the replay cutoff"}
    if not source_identity_verified:
        return {"status": REVIEW_REQUIRED, "reason": "provider or contract identity is unverified"}
    if not trusted_baseline:
        return {"status": REVIEW_REQUIRED, "reason": "trusted source hash baseline unavailable"}
    if provider == "MT5" and requires_utc and not historical_offset_proven:
        return {"status": REVIEW_REQUIRED, "reason": "historical MT5 UTC offset is unverified"}
    if calendar is None or not calendar.valid_for(provider, symbol, contract, timeframe,
                                                  previous_open, current_open):
        return {"status": REVIEW_REQUIRED, "reason": "versioned calendar does not cover this interval"}

    missing = [stamp for stamp in calendar.expected_opens
               if previous_open < stamp < current_open]
    if missing:
        return {"status": REVIEW_REQUIRED, "reason": "expected open-session bars are missing",
                "missing_open_count": len(missing), "missing_open_timestamps": missing,
                "calendar_version": calendar.version}
    if current_open - previous_open > period and not calendar.explains_closure(
            previous_open + period, current_open):
        return {"status": REVIEW_REQUIRED,
                "reason": "calendar does not document the full non-trading interval",
                "missing_open_count": 0, "calendar_version": calendar.version}
    return {"status": ACCEPTED, "reason": "contiguous bars or calendar-explained closure",
            "missing_open_count": 0, "calendar_version": calendar.version}


def validate_source_claim(*, observed_provider: str, declared_provider: str,
                          observed_symbol: str, declared_symbol: str,
                          observed_contract: str, declared_contract: str) -> dict:
    if (observed_provider != declared_provider or observed_symbol != declared_symbol
            or observed_contract != declared_contract):
        return {"status": REJECTED, "reason": "provider or contract substitution"}
    if observed_provider not in {"MT5", "Dukascopy"}:
        return {"status": REJECTED, "reason": "unapproved provider"}
    if observed_provider == "Dukascopy" and observed_symbol not in {"UKOUSD", "USOUSD"}:
        return {"status": REJECTED, "reason": "Dukascopy is approved only for Brent and WTI"}
    return {"status": ACCEPTED, "reason": "provider and contract match"}


def build_replay_windows(bar_opens: list[int], edge_statuses: list[str], warmup_bars: int) -> dict:
    """Split at every non-accepted edge and quarantine warm-up rows deterministically."""
    if warmup_bars < 0 or len(edge_statuses) != max(0, len(bar_opens) - 1):
        raise ValueError("edge count must be N-1 and warmup_bars must be non-negative")
    if any(b <= a for a, b in zip(bar_opens, bar_opens[1:])):
        raise ValueError("bar opens must be strictly increasing")
    cuts = [i for i, status in enumerate(edge_statuses) if status != ACCEPTED]
    segments = []
    start = 0
    for cut in cuts:
        segments.append((start, cut))
        start = cut + 1
    if bar_opens:
        segments.append((start, len(bar_opens) - 1))

    windows = []
    quarantined = set()
    for segment_index, (left, right) in enumerate(segments):
        if left > right:
            continue
        left_quarantine = warmup_bars if (left == 0 or left - 1 in cuts) else 0
        right_quarantine = warmup_bars if right in cuts else 0
        for idx in range(left, min(right + 1, left + left_quarantine)):
            quarantined.add(idx)
        for idx in range(max(left, right - right_quarantine + 1), right + 1):
            quarantined.add(idx)
        usable = [idx for idx in range(left, right + 1) if idx not in quarantined]
        if usable:
            windows.append({"segment": segment_index, "start_index": usable[0],
                            "end_index": usable[-1], "bar_indices": usable,
                            "start_open": bar_opens[usable[0]], "end_open": bar_opens[usable[-1]]})
    excluded_edges = [{"edge_index": i, "left_open": bar_opens[i],
                       "right_open": bar_opens[i + 1], "status": edge_statuses[i]}
                      for i in cuts]
    return {"windows": windows, "quarantined_bar_indices": sorted(quarantined),
            "excluded_edges": excluded_edges,
            "denominator_bar_indices": [i for w in windows for i in w["bar_indices"]],
            "warmup_bars": warmup_bars}


def restore_local_fixture(source_root: Path, destination_root: Path,
                          relative_paths: list[str]) -> dict:
    """Restore exact local fixture bytes and emit a deterministic inventory; no network."""
    source = source_root.resolve()
    destination = destination_root.resolve()
    if (source == destination or source in destination.parents
            or destination in source.parents):
        raise ValueError("destination must be outside the immutable source fixture")
    items = []
    for relative in sorted(set(relative_paths)):
        rel = Path(relative)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("restore paths must remain relative to the fixture")
        input_path = (source / rel).resolve()
        if source not in input_path.parents:
            raise ValueError("restore path resolves outside the fixture")
        data = input_path.read_bytes()
        output_path = destination / rel
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(data)
        items.append({"path": rel.as_posix(), "bytes": len(data),
                      "sha256": sha256(data).hexdigest()})
    inventory = {"mode": "offline-local-restore", "files": items}
    inventory_bytes = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode("utf-8")
    inventory_hash = sha256(inventory_bytes).hexdigest()
    (destination / "inventory.json").write_bytes(inventory_bytes)
    return {**inventory, "inventory_sha256": inventory_hash,
            "replay_input_sha256": inventory_hash}


def replay_restored_fixture(destination_root: Path, relative_csv: str) -> dict:
    """Produce a deterministic, causal fixture replay receipt from local CSV bytes.

    This is an offline plumbing check only: each closed input candle is copied to
    one output record. It is not an ICT signal or a certification of market data.
    """
    import csv
    import io

    root = destination_root.resolve()
    rel = Path(relative_csv)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("replay path must remain relative to restored fixture")
    path = (root / rel).resolve()
    if root not in path.parents:
        raise ValueError("replay path resolves outside restored fixture")
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    required = {"time_epoch", "open", "high", "low", "close", "closed"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("fixture CSV lacks required closed-candle columns")
    output = []
    prior = None
    for row in reader:
        stamp = int(row["time_epoch"])
        if prior is not None and stamp <= prior:
            raise ValueError("fixture candle opens must be strictly increasing")
        if row["closed"].strip().lower() not in {"true", "1"}:
            raise ValueError("fixture replay rejects open candles")
        o, h, low, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        if not (low <= min(o, c) <= max(o, c) <= h):
            raise ValueError("fixture candle OHLC is invalid")
        output.append({"time_epoch": stamp, "open": o, "high": h,
                       "low": low, "close": c, "decision": "fixture_copy_closed_bar"})
        prior = stamp
    payload = json.dumps(output, sort_keys=True, separators=(",", ":")).encode("utf-8")
    (root / "replay-output.json").write_bytes(payload)
    return {"mode": "offline-fixture-only", "rows": len(output),
            "replay_output_sha256": sha256(payload).hexdigest()}
