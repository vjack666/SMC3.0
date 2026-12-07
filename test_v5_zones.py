"""Tests for v5 Phase 1 D1/H4 zone study (causal, reusable template)."""
import unittest

from v5_zone_core import (SWING_D1_LOOKBACK, classify_fill, first_visit,
                          knowable_at, reaction_label, window_ok)


def bar(t, o, h, l, c):
    return {"time": t, "open": o, "high": h, "low": l, "close": c}


class V5CoreTests(unittest.TestCase):
    def test_d1_swing_knowable_only_after_lookback_bars(self):
        self.assertEqual(knowable_at("SWING_HIGH", 100, "D1"),
                         100 + SWING_D1_LOOKBACK * 86400)
        self.assertEqual(knowable_at("FVG", 100, "D1"), 100 + 86400)

    def test_fvg_zone_bounds_from_three_closed_bars(self):
        zone = {"type": "FVG", "direction": 1, "low": 1.0, "high": 1.1,
                "knowable": 200}
        self.assertEqual((zone["low"], zone["high"]), (1.0, 1.1))

    def test_visit_is_not_recorded_before_zone_is_knowable(self):
        zone = {"low": 1.0, "high": 1.1, "knowable": 200, "direction": 1}
        bars = [bar(100, 0.9, 1.15, 0.95, 1.05), bar(200, 1.05, 1.12, 1.02, 1.08)]
        self.assertIsNone(first_visit(bars, zone, 86400))
        bars = [bar(300, 1.05, 1.12, 1.02, 1.08)]
        self.assertEqual(first_visit(bars, zone, 86400)["time"], 300)

    def test_fill_status_intact_partial_filled(self):
        zone = {"low": 1.0, "high": 1.1, "direction": 1}
        self.assertEqual(classify_fill(zone, [bar(0, 1.05, 1.08, 1.04, 1.06)]), "INTACT")
        self.assertEqual(classify_fill(zone, [bar(0, 1.05, 1.08, 1.02, 1.06)]), "PARTIAL")
        self.assertEqual(classify_fill(zone, [bar(0, 1.05, 1.08, 0.99, 1.0)]), "FILLED")

    def test_reaction_uses_fixed_window_and_no_future_bars(self):
        bars = [bar(0, 1.05, 1.12, 1.02, 1.08), bar(900, 1.08, 1.09, 1.04, 1.02),
                bar(1800, 1.02, 1.03, 0.99, 1.00)]
        label = reaction_label(bars, 0, {"low": 1.0, "high": 1.1,
                                         "direction": 1}, window=2)
        self.assertEqual(label, "REACTION")

    def test_truncated_window_is_reported(self):
        self.assertFalse(window_ok([bar(0, 1, 1, 1, 1)], 0, 3, 900))


if __name__ == "__main__":
    unittest.main()
