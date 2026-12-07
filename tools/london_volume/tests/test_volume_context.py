import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from volume_context_core import (activity_trend, body_range, classify_context,
                                 reaction_at_level, volume_ratio)


def rows(n=30, base=100.0, slope=0.0):
    return [{"time": i, "open": 1.0, "high": 1.2, "low": 0.9, "close": 1.1,
             "tick_volume": base + slope * i, "real_volume": 0} for i in range(n)]


def test_volume_ratio_requires_20_prior_closed_bars():
    assert volume_ratio(rows(20), window=20) is None
    r = volume_ratio(rows(21, base=100, slope=5), window=20)
    assert r is not None and r > 1.0


def test_activity_trend_rising_falling_flat():
    assert activity_trend(rows(30, slope=5)) == "RISING"
    assert activity_trend(rows(30, slope=-5)) == "FALLING"
    assert activity_trend(rows(30, slope=0)) == "FLAT"


def test_body_range_and_reaction_are_direction_aware():
    bar = {"open": 1.0, "high": 1.2, "low": 0.9, "close": 1.15}
    body, rng, ratio = body_range(bar)
    assert body == pytest.approx(0.15) and rng == pytest.approx(0.3)
    assert ratio == pytest.approx(0.5)
    prior = rows(25)
    for row in prior:
        row["high"] = 1.10
        row["low"] = 0.95
    assert reaction_at_level(bar, prior[:-1], window=20) == "ABOVE_PRIOR_RANGE"


def test_context_never_authorizes_entry():
    bar = {"open": 1.0, "high": 1.2, "low": 0.9, "close": 1.15}
    out = classify_context(bar, 1.4, "FALLING", "ABOVE_PRIOR_RANGE")
    assert out["label"] == "PRICE_UP_DECLINING_TICK_ACTIVITY"
    assert out["entry_authorized"] is False and out["veto"] is False
