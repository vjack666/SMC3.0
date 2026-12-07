"""Labeling rules for the NY opening-range backtest (frozen before results)."""
import unittest

from ny_box_backtest_core import (BAR15, BAR5, box_from_m15, decision_b,
                                  first_touch_from_below, forward_hour_from_a,
                                  label_window, wilson)


def bar(t, o, h, l, c):
    return {"time": t, "open": o, "high": h, "low": l, "close": c}


class LabelTests(unittest.TestCase):
    def test_two_consecutive_closes_above_high_is_break(self):
        self.assertEqual(label_window([101, 102, 100, 99], 100, 95)[0], "BREAK")

    def test_any_close_at_or_below_midpoint_is_rejection(self):
        self.assertEqual(label_window([100, 95, 98, 99], 100, 95)[0], "REJECTION")

    def test_neither_condition_is_lateral(self):
        self.assertEqual(label_window([100, 98, 99, 98.5], 100, 95)[0], "LATERAL")

    def test_truncated_window_is_reported_not_labeled(self):
        self.assertEqual(label_window([100, 98, 99], 100, 95)[0], "INCOMPLETE")

    def test_first_touch_requires_open_below_and_comes_after_box_close(self):
        box = {"open": 0, "close": 900, "high": 100, "low": 95, "mid": 97.5}
        bars = [bar(0, 99, 101, 98, 100), bar(900, 99.5, 100.5, 99, 100.2),
                bar(1800, 100.5, 102, 100, 101)]
        self.assertEqual(first_touch_from_below(bars, box, 7200)["time"], 900)

    def test_box_is_frozen_from_the_single_opening_candle(self):
        bars = [bar(0, 99, 101.4, 98.2, 100.1), bar(900, 100, 103, 99, 102)]
        box = box_from_m15(bars, 0, 7200)
        self.assertEqual((box["high"], box["low"], box["close"]), (101.4, 98.2, 900))
        self.assertEqual(box["session_end"], 86400 - 7200)

    def test_decision_b_never_leaks_into_a(self):
        m5 = [bar(0, 100, 101, 99, 100), bar(300, 100, 100.5, 98, 98.5),
              bar(600, 98.5, 99, 97, 97.5)]
        result = decision_b(m5, decision_time=0, swing_low=99, high=105,
                            forward=12)
        self.assertEqual(result["occurred"], True)
        self.assertNotIn("label_a", result)

    def test_wilson_interval_is_bounded(self):
        low, high = wilson(3, 10)
        self.assertTrue(0 <= low <= 0.3 <= high <= 1)

    def test_forward_hour_reference_is_independent_of_decision_b(self):
        m5 = [bar(t, 100, 101, 99, 100) for t in range(300, 3900, 300)]
        m5[-1] = bar(3600, 100, 108, 99, 107)
        result = forward_hour_from_a(m5, decision_time=0, high=105)
        self.assertTrue(result["complete"])
        self.assertTrue(result["reclaimed_high"])


if __name__ == "__main__":
    unittest.main()
