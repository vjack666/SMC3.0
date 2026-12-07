"""Tests for full-history v3 clock scenarios, volume ratios and paper execution."""
import unittest
from datetime import date

from ny_box_full_core import (clock_offset, effort_result_at, relative_volume,
                              paper_short_r, seasonal_dst_broker_offset)


class FullHistoryCoreTests(unittest.TestCase):
    def test_fixed_and_seasonal_clock_scenarios_are_distinct(self):
        self.assertEqual(clock_offset("fixed_plus2", date(2026, 1, 15)), 7200)
        self.assertEqual(clock_offset("seasonal_plus2_plus3", date(2026, 1, 15)), 7200)
        self.assertEqual(clock_offset("seasonal_plus2_plus3", date(2026, 7, 15)), 10800)

    def test_seasonal_transitions_follow_european_dst(self):
        self.assertEqual(seasonal_dst_broker_offset(date(2026, 3, 29)), 10800)
        self.assertEqual(seasonal_dst_broker_offset(date(2026, 10, 25)), 7200)

    def test_relative_volume_requires_twenty_prior_bars(self):
        values = [10] * 19 + [30]
        self.assertIsNone(relative_volume(values, 19))
        values = [10] * 20 + [30]
        self.assertEqual(relative_volume(values, 20), 3.0)

    def test_effort_result_matches_repo_rule(self):
        volumes = [10, 10, 10, 10, 30, 30, 30]
        ranges = [10, 10, 10, 10, 1, 1, 1]
        out = effort_result_at(volumes, ranges, lookback=7)
        self.assertTrue(out["available"])
        self.assertTrue(out["divergence"])
        self.assertGreater(out["volume_ratio"], 1.5)
        self.assertLess(out["range_ratio"], 0.8)

    def test_paper_short_uses_two_r_and_one_tick_stop(self):
        result = paper_short_r(entry=1.5700, touch_high=1.5710, tick=0.00001,
                               bars=[(100, 1.5702, 1.5675), (200, 1.5705, 1.5680)],
                               max_bars=12)
        self.assertEqual(result["stop"], 1.57101)
        self.assertEqual(result["target"], 1.56798)
        self.assertEqual(result["r_multiple"], 2.0)


if __name__ == "__main__":
    unittest.main()
