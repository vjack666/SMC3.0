"""Deterministic synthetic fixture for the ICT-06/07 integration gate.

This module creates no market evidence. Its bars exist only to test causal
prefix handling and capture identity across future exporter/renderer entrypoints.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json


TIMEFRAME_SECONDS = {"D1": 86_400, "H4": 14_400, "H1": 3_600, "M15": 900}
ACTIVE_TIMEFRAMES = tuple(TIMEFRAME_SECONDS)
BASE_UTC = 1_767_225_600  # 2026-01-01T00:00:00Z; fixture coordinate only.
SYNTHETIC_NOT_MARKET_DATA = "SYNTHETIC_NOT_MARKET_DATA"


@dataclass(frozen=True)
class Fixture:
    capture_id: str
    provenance: dict
    cutoff_utc: int
    bars: dict[str, tuple[dict, ...]]

    def as_dict(self) -> dict:
        return {
            "capture_id": self.capture_id,
            "provenance": self.provenance,
            "cutoff_utc": self.cutoff_utc,
            "timeframes": {
                tf: [dict(bar) for bar in self.bars[tf]] for tf in ACTIVE_TIMEFRAMES
            },
        }

    def canonical_bytes(self) -> bytes:
        return json.dumps(
            self.as_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()


def require_active_timeframe(timeframe: str) -> str:
    """Reject retired timeframes before any new-path data access."""
    if timeframe not in TIMEFRAME_SECONDS:
        raise ValueError(f"unsupported active timeframe: {timeframe}")
    return timeframe


def closed_prefix(rows: tuple[dict, ...], timeframe: str, cutoff_utc: int) -> tuple[dict, ...]:
    """Return bars whose nominal close is at/before cutoff; never use an open bar."""
    seconds = TIMEFRAME_SECONDS[require_active_timeframe(timeframe)]
    return tuple(dict(row) for row in rows if row["opened_utc"] + seconds <= cutoff_utc)


def create_fixture(
    capture_id: str = "ict3-m5-synthetic-v1", cutoff_utc: int | None = None
) -> Fixture:
    """Create four deterministic OHLC series with explicit non-market provenance."""
    cutoff_utc = int(cutoff_utc if cutoff_utc is not None else BASE_UTC + 6 * TIMEFRAME_SECONDS["D1"])
    bars = {}
    for timeframe, seconds in TIMEFRAME_SECONDS.items():
        values = []
        base = 1.10000
        for index in range(6):
            opened = cutoff_utc - (6 - index) * seconds
            open_price = round(base + index * 0.00010, 5)
            close_price = round(open_price + (0.00005 if index % 2 == 0 else -0.00003), 5)
            high = round(max(open_price, close_price) + 0.00004, 5)
            low = round(min(open_price, close_price) - 0.00004, 5)
            values.append({
                "opened_utc": opened,
                "open": open_price,
                "high": high,
                "low": low,
                "close": close_price,
                "closed_utc": opened + seconds,
            })
        bars[timeframe] = tuple(values)

    return Fixture(
        capture_id=capture_id,
        provenance={
            "classification": SYNTHETIC_NOT_MARKET_DATA,
            "provider": None,
            "source_revision": "fixture-generator-v1",
            "instrument": "SYNTHETIC-EURUSD-SHAPED",
            "clock_basis": "synthetic Unix UTC coordinates; not provider time evidence",
            "purpose": "causal prefix and downstream capture-identity integration tests",
        },
        cutoff_utc=cutoff_utc,
        bars=bars,
    )


def raw_engine_rows(fixture: Fixture) -> dict[str, tuple[tuple, ...]]:
    """Adapt the fixture to ict.read_bars' row shape, including one successor.

    The seventh row is only a boundary successor for close detection; it is not
    part of the fixture's six-bar analytical capture.
    """
    output = {}
    for timeframe, _seconds in TIMEFRAME_SECONDS.items():
        rows = [
            (bar["opened_utc"], bar["open"], bar["high"], bar["low"], bar["close"])
            for bar in fixture.bars[timeframe]
        ]
        last = fixture.bars[timeframe][-1]
        successor_open = fixture.cutoff_utc
        rows.append((successor_open, last["close"], last["close"] + 0.00004,
                     last["close"] - 0.00004, last["close"]))
        output[timeframe] = tuple(rows)
    return output


def synthetic_engine_rows(fixture: Fixture, count: int = 550) -> dict[str, tuple[tuple, ...]]:
    """Build deterministic, well-formed OHLC rows for the pinned motor.

    Rows are synthetic test inputs, not reconstructed or observed prices. Each
    timeframe has ``count`` nominally closed bars and one successor boundary.
    """
    if count < 40:
        raise ValueError("synthetic motor fixture requires at least 40 bars per timeframe")
    output = {}
    for timeframe, seconds in TIMEFRAME_SECONDS.items():
        rows = []
        first_open = fixture.cutoff_utc - count * seconds
        for index in range(count):
            opened = first_open + index * seconds
            # A deterministic bounded sawtooth with small alternating bodies.
            open_price = round(1.10000 + (index % 24) * 0.00005, 5)
            body_units = (index % 7) - 3
            close_price = round(open_price + body_units * 0.00002, 5)
            high = round(max(open_price, close_price) + (2 + index % 3) * 0.00002, 5)
            low = round(min(open_price, close_price) - (2 + index % 2) * 0.00002, 5)
            rows.append((opened, open_price, high, low, close_price))
        last_close = rows[-1][-1]
        rows.append((fixture.cutoff_utc, last_close, last_close + 0.00004,
                     last_close - 0.00004, last_close))
        output[timeframe] = tuple(rows)
    return output

