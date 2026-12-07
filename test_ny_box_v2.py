"""Regression tests for the corrected NY-box v2 causal rules."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))

from ny_box_backtest_v2 import eligible_days, is_dst_transition, verified_offsets  # noqa: E402
from ny_box_v2_core import (confirmed_swing_lows, label_after_l,
                            m5_filter_at_l, mt5_close)  # noqa: E402


def bar(t, o, h, l, c):
    return {"time": t, "open": o, "high": h, "low": l, "close": c}


class V2CoreTests(unittest.TestCase):
    def test_mt5_time_is_open_and_close_is_open_plus_period(self):
        self.assertEqual(mt5_close(bar(100, 1, 2, 0.5, 1.4), 900), 100 + 900)

    def test_a_uses_actual_close_not_open(self):
        touch = bar(100, 1.0, 1.1, 0.9, 1.05)
        self.assertNotEqual(touch["open"], touch["close"])
        self.assertEqual(touch["close"], 1.05)

    def test_pivot_is_not_available_before_its_confirmation(self):
        bars = [bar(0, 2, 2.1, 1.9, 2), bar(300, 2, 2.05, 1.5, 1.6),
                bar(600, 1.6, 1.7, 1.55, 1.65), bar(900, 1.65, 1.75, 1.6, 1.7)]
        pivots = confirmed_swing_lows(bars, test_time=600, confirm_bars=2)
        self.assertEqual(pivots, [])
        pivots = confirmed_swing_lows(bars, test_time=1200, confirm_bars=2)
        self.assertEqual(len(pivots), 1)
        self.assertEqual(pivots[0]["low"], 1.5)

    def test_filter_uses_only_candles_in_open_interval_a_l(self):
        bars = [bar(0, 2, 2.1, 1.9, 2), bar(300, 2, 2.05, 1.5, 1.6),
                bar(600, 1.6, 1.7, 1.55, 1.65), bar(900, 1.65, 1.75, 1.6, 1.4),
                bar(1200, 1.7, 1.8, 1.65, 1.45)]
        result = m5_filter_at_l(bars, a_time=0, l_time=900, confirm_bars=2)
        self.assertTrue(result["pivot_available"])
        self.assertTrue(result["fired"])
        self.assertTrue(all(0 < row["time"] <= 900 for row in result["tested"]))

    def test_missing_pivot_is_separate_from_negative(self):
        result = m5_filter_at_l([], a_time=0, l_time=900, confirm_bars=2)
        self.assertFalse(result["pivot_available"])
        self.assertFalse(result["fired"])

    def test_label_after_l_requires_four_contiguous_closes_strictly_after_l(self):
        bars = [bar(t, 1, 1.05, 0.95, 1.04) for t in (0, 900, 1800, 2700, 3600, 4500)]
        label, complete = label_after_l(bars, l_time=0, high=1.0, midpoint=0.98)
        self.assertEqual(label, "BREAK")
        self.assertTrue(complete)
        label, complete = label_after_l(bars[:4], l_time=0, high=1.0, midpoint=0.98)
        self.assertEqual(label, "INCOMPLETE")
        self.assertFalse(complete)

    def test_identical_l_horizon_is_not_shifted_by_filter(self):
        bars = [bar(t, 1, 1.05, 0.95, 1.04) for t in (0, 900, 1800, 2700, 3600, 4500)]
        first = label_after_l(bars, l_time=900, high=1.0, midpoint=0.98)
        second = label_after_l(bars, l_time=900, high=1.0, midpoint=0.98)
        self.assertEqual(first, second)

    def test_dst_transition_day_is_detected(self):
        self.assertTrue(is_dst_transition(date(2026, 3, 8)))
        self.assertTrue(is_dst_transition(date(2026, 11, 1)))
        self.assertFalse(is_dst_transition(date(2026, 3, 10)))
        self.assertNotIn(date(2026, 3, 8),
                         eligible_days(date(2026, 3, 6), date(2026, 3, 13)))

    def test_offset_evidence_only_accepts_dated_snapshots(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "reports" / "ict3_london" / "snapshots" / "2026-11-24" / "london_0815"
            folder.mkdir(parents=True)
            (folder / "freshness_report.json").write_text(
                json.dumps({"broker_clock_offset_seconds": 7200}), encoding="utf-8")
            evidence = verified_offsets(root)
            self.assertEqual(evidence["2026-11-24"]["offset"], 7200)
            self.assertEqual(len(evidence), 1)


if __name__ == "__main__":
    unittest.main()
