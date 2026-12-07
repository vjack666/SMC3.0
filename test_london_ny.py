"""Tests for the London→NY replay shared contract and frozen classifications."""
import unittest
from datetime import date

from london_ny_core import (FIRST_HOUR_BARS, M15, classify_close,
                            classify_fvg_visit, first_closed_bar, is_ambiguous,
                            london_ny_cutoffs, retest_detected, sustained_or_reversed,
                            zone_id)


def bar(t, o, h, l, c):
    return {"time": t, "open": o, "high": h, "low": l, "close": c}


class CoreTests(unittest.TestCase):
    def test_cutoffs_are_dst_aware_and_in_ecuador_time_label(self):
        cuts = london_ny_cutoffs(date(2026, 7, 15))
        self.assertEqual(cuts["london_open_local"], "08:00 Europe/London")
        self.assertEqual(cuts["ny_open_local"], "08:00 America/New_York")
        self.assertEqual(cuts["london_open_utc"].hour, 7)   # BST
        self.assertEqual(cuts["ny_open_utc"].hour, 12)       # EDT
        winter = london_ny_cutoffs(date(2026, 1, 15))
        self.assertEqual(winter["london_open_utc"].hour, 8)  # GMT
        self.assertEqual(winter["ny_open_utc"].hour, 13)      # EST

    def test_first_closed_bar_excludes_bar_at_cutoff(self):
        bars = [bar(0, 1, 1, 1, 1), bar(900, 1, 1, 1, 1), bar(1800, 1, 1, 1, 1)]
        self.assertEqual(first_closed_bar(bars, 0, 900)["time"], 900)
        self.assertEqual(first_closed_bar(bars, 900, 900)["time"], 1800)

    def test_zone_id_is_stable(self):
        a = zone_id("H4", 100, "FVG", -1, 1.2, 1.3)
        b = zone_id("H4", 100, "FVG", -1, 1.2, 1.3)
        self.assertEqual(a, b)
        self.assertNotEqual(a, zone_id("H4", 101, "FVG", -1, 1.2, 1.3))

    def test_classify_close_relative_to_box_and_fvg(self):
        result = classify_close(1.31, 1.20, 1.25, {"low": 1.29, "high": 1.30})
        self.assertEqual(result["box"], "ABOVE_BOX")
        self.assertEqual(result["fvg"], "ABOVE_FVG")

    def test_visit_outcomes_are_direction_aware(self):
        zone = {"low": 1.29, "high": 1.30, "direction": 1}
        self.assertEqual(classify_fvg_visit(1.31, zone), "REJECTION")
        self.assertEqual(classify_fvg_visit(1.295, zone), "PENETRATION")
        self.assertEqual(classify_fvg_visit(1.28, zone), "INVALIDATION")
        self.assertEqual(classify_fvg_visit(1.32, zone), "NO_TOUCH")

    def test_ambiguous_intrabar_order_is_flagged(self):
        zone = {"low": 1.29, "high": 1.30, "direction": 1}
        self.assertTrue(is_ambiguous(bar(0, 1.3, 1.32, 1.28, 1.30), zone))
        self.assertFalse(is_ambiguous(bar(0, 1.3, 1.31, 1.295, 1.30), zone))

    def test_retest_requires_break_then_return_with_closed_bar(self):
        bars = [bar(0, 1.3, 1.31, 1.29, 1.28), bar(M15, 1.28, 1.30, 1.28, 1.295)]
        self.assertTrue(retest_detected(bars, 1.30, 0, [M15]))
        self.assertFalse(retest_detected(bars[:1], 1.30, 0, []))

    def test_sustained_reversed_or_range_is_frozen(self):
        london = {"outcome": "REJECTION", "direction": 1}
        self.assertEqual(sustained_or_reversed(london, [1.31, 1.32, 1.31], 1.29, 1.30),
                         "SUSTAINED")
        self.assertEqual(sustained_or_reversed(london, [1.28, 1.27, 1.26], 1.29, 1.30),
                         "REVERSED")
        self.assertEqual(sustained_or_reversed(london, [1.295, 1.30, 1.295], 1.29, 1.30),
                         "RANGE")
        self.assertEqual(FIRST_HOUR_BARS, 4)


if __name__ == "__main__":
    unittest.main()
