"""Synthetic-only causal replay harness for ICT3 Module 5 preparation.

This module deliberately has no archive, MT5, network, or production imports.
It is a scaffolding for checks only; it does not calculate trading returns.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable, Iterable


SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}
ALLOWED_STATUSES = {"ACCEPTED", "REVIEW_REQUIRED", "REJECTED"}


@dataclass(frozen=True)
class Candle:
    provider: str
    symbol: str
    timeframe: str
    opened: int
    open: float
    high: float
    low: float
    close: float
    segment_id: str
    certification: str
    source_kind: str = "SYNTHETIC_FIXTURE"


@dataclass(frozen=True)
class Observation:
    observed_on: date
    segment_id: str
    value: float


@dataclass(frozen=True)
class Profile:
    # Baseline + exactly one changed parameter for controlled comparisons.
    values: tuple[tuple[str, float], ...]


def validate_candle(row: Candle) -> None:
    if row.timeframe not in SECONDS:
        raise ValueError(f"unsupported timeframe: {row.timeframe}")
    if row.certification not in ALLOWED_STATUSES:
        raise ValueError(f"unsupported certification: {row.certification}")
    if row.source_kind != "SYNTHETIC_FIXTURE":
        raise ValueError("this harness accepts synthetic fixtures only")
    if row.provider == "DUKASCOPY" and row.symbol not in {"UKOUSD", "USOUSD"}:
        raise ValueError("Dukascopy fixtures are restricted to Brent/WTI symbols")
    if row.high < max(row.open, row.close) or row.low > min(row.open, row.close):
        raise ValueError("invalid OHLC envelope")
    if row.low > row.high:
        raise ValueError("low exceeds high")


def closed_prefix(rows: Iterable[Candle], cutoff: int) -> tuple[Candle, ...]:
    """Return only closed bars at cutoff, with status/provenance preserved."""
    selected = []
    for row in rows:
        validate_candle(row)
        if row.opened + SECONDS[row.timeframe] <= cutoff:
            selected.append(row)
    return tuple(sorted(selected, key=lambda r: (r.provider, r.symbol,
                                                 r.timeframe, r.opened,
                                                 r.segment_id)))


def accepted_segments(rows: Iterable[Candle], cutoff: int) -> dict[str, tuple[Candle, ...]]:
    """Group accepted closed bars by immutable segment; never bridge segments."""
    groups: dict[str, list[Candle]] = {}
    for row in closed_prefix(rows, cutoff):
        if row.certification == "ACCEPTED":
            groups.setdefault(row.segment_id, []).append(row)
    return {key: tuple(value) for key, value in sorted(groups.items())}


def inventory_counts(rows: Iterable[Candle], cutoff: int) -> dict[str, int]:
    all_rows = tuple(rows)
    closed = closed_prefix(all_rows, cutoff)
    accepted = sum(row.certification == "ACCEPTED" for row in closed)
    review = sum(row.certification == "REVIEW_REQUIRED" for row in closed)
    rejected = sum(row.certification == "REJECTED" for row in closed)
    # Denominator is accepted, closed synthetic rows only; unresolved/rejected
    # rows are explicit exclusions and cannot silently enter downstream stats.
    return {
        "closed_rows_total": len(closed),
        "accepted_rows_denominator": accepted,
        "review_required_excluded": review,
        "rejected_excluded": rejected,
        "open_or_future_excluded": len(all_rows) - len(closed),
    }


def replay_by_segment(rows: Iterable[Candle], cutoff: int,
                      evaluator: Callable[[tuple[Candle, ...]], object]) -> dict[str, object]:
    """Evaluator sees one accepted segment at a time, after cutoff filtering."""
    grouped = accepted_segments(rows, cutoff)
    return {segment: evaluator(segment_rows)
            for segment, segment_rows in grouped.items()}


def assert_prefix_invariant(rows: Iterable[Candle], cutoffs: Iterable[int],
                            evaluator: Callable[[tuple[Candle, ...]], object]) -> None:
    """Compare full fixture input and explicit prefix under identical cutoffs."""
    all_rows = tuple(rows)
    for cutoff in cutoffs:
        full = replay_by_segment(all_rows, cutoff, evaluator)
        explicit_prefix = tuple(row for row in all_rows
                                if row.opened + SECONDS.get(row.timeframe, 0) <= cutoff)
        prefix = replay_by_segment(explicit_prefix, cutoff, evaluator)
        if full != prefix:
            raise AssertionError(f"prefix divergence at cutoff {cutoff}")


def chronological_split(observations: Iterable[Observation], split: date):
    rows = tuple(observations)
    calibration = tuple(row for row in rows if row.observed_on < split)
    out_of_sample = tuple(row for row in rows if row.observed_on >= split)
    if {row.segment_id for row in calibration} & {row.segment_id for row in out_of_sample}:
        raise ValueError("segment crosses calibration/OOS boundary")
    return calibration, out_of_sample


def require_one_parameter_change(baseline: Profile, candidate: Profile) -> str:
    before, after = dict(baseline.values), dict(candidate.values)
    if before.keys() != after.keys():
        raise ValueError("profiles must declare the same parameter set")
    changed = [key for key in before if before[key] != after[key]]
    if len(changed) != 1:
        raise ValueError("profiles must differ in exactly one variable")
    return changed[0]
