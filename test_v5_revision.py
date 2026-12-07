"""Tests for the v5 revision: FVG-only first contacts, active D1 overlap, frozen outcomes."""
import unittest

from v5_revision_core import (H4, active_at, contact_bar, d1_id, fvg_from_three,
                              outcome_at, overlap_with, valid_fvg_formation)


def bar(t, o, h, l, c):
    return {"time": t, "open": o, "high": h, "low": l, "close": c}


class V5RevisionTests(unittest.TestCase):
    def test_fvg_requires_three_contiguous_closed_bars(self):
        bars = [bar(0, 1, 1.0, 0.9, 0.95), bar(H4, 1, 1.05, 0.95, 1.0),
                bar(2 * H4, 1.1, 1.12, 1.06, 1.1)]
        self.assertTrue(valid_fvg_formation(bars, 2))
        zone = fvg_from_three(bars, 2)
        self.assertEqual(zone["direction"], 1)
        self.assertEqual((zone["low"], zone["high"]), (1.0, 1.06))
        self.assertEqual(zone["confirm"], 3 * H4)

    def test_gapped_formation_is_rejected(self):
        bars = [bar(0, 1, 1.0, 0.9, 0.95), bar(H4, 1, 1.05, 0.95, 1.0),
                bar(3 * H4, 1.1, 1.12, 1.06, 1.1)]
        self.assertFalse(valid_fvg_formation(bars, 2))

    def test_first_contact_requires_bar_after_confirm_and_boundary_counts(self):
        zone = {"low": 1.0, "high": 1.06, "confirm": 4 * H4}
        bars = [bar(3 * H4, 1.1, 1.12, 1.01, 1.05),
                bar(4 * H4, 1.05, 1.06, 1.02, 1.04)]
        self.assertEqual(contact_bar(bars, zone, H4)["time"], 4 * H4)
        zone2 = dict(zone, confirm=4 * H4)
        self.assertEqual(contact_bar(bars, zone2, H4)["time"], 4 * H4)

    def test_d1_zone_active_only_when_confirmed_and_not_invalidated(self):
        zone = {"id": d1_id("D1", 0, "FVG"), "type": "FVG", "direction": 1,
                "low": 1.0, "high": 1.05, "knowable": 100, "far": 1.0}
        closes = [(200, 1.02), (300, 1.01)]
        self.assertTrue(active_at(zone, 350, closes))
        self.assertFalse(active_at(zone, 450, closes + [(400, 0.99)]))

    def test_overlap_records_only_active_zones(self):
        zones = [{"id": "z1", "type": "FVG", "low": 1.02, "high": 1.04,
                  "direction": 1, "knowable": 100, "far": 1.02}]
        hit = overlap_with({"low": 1.0, "high": 1.06}, zones, 200, [(200, 1.03)])
        self.assertEqual([row["id"] for row in hit], ["z1"])

    def test_bullish_rejection_invalidation_and_deeper_are_distinct(self):
        zone = {"low": 1.0, "high": 1.06, "direction": 1}
        after = [bar(t, 1.03, 1.04, 1.02, close) for t, close in
                 ((H4, 1.09), (2 * H4, 1.08), (3 * H4, 1.07))]
        self.assertEqual(outcome_at(after, zone, H4), "REJECTION")
        after = [bar(t, 1.03, 1.04, 0.98, 0.99) for t in (H4, 2 * H4, 3 * H4)]
        self.assertEqual(outcome_at(after, zone, H4), "INVALIDATION")
        after = [bar(t, 1.03, 1.05, 1.01, 1.02) for t in (H4, 2 * H4, 3 * H4)]
        self.assertEqual(outcome_at(after, zone, H4), "DEEPER_PENETRATION")
        self.assertEqual(outcome_at(after[:2], zone, H4), "INCOMPLETE")

    def test_bearish_outcomes_are_mirrored(self):
        zone = {"low": 1.0, "high": 1.06, "direction": -1}
        after = [bar(t, 1.03, 1.04, 1.02, close) for t, close in
                 ((H4, 0.97), (2 * H4, 0.96), (3 * H4, 0.95))]
        self.assertEqual(outcome_at(after, zone, H4), "REJECTION")
        after = [bar(t, 1.03, 1.08, 1.02, 1.09) for t in (H4, 2 * H4, 3 * H4)]
        self.assertEqual(outcome_at(after, zone, H4), "INVALIDATION")


if __name__ == "__main__":
    unittest.main()
