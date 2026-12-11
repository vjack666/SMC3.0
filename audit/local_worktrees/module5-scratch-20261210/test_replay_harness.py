from datetime import date
import unittest

from replay_harness import (Candle, Observation, Profile, assert_prefix_invariant,
                            chronological_split, closed_prefix, inventory_counts,
                            replay_by_segment, require_one_parameter_change)


def bar(tf, opened, segment, status="ACCEPTED", provider="MT5", symbol="EURUSD", close=1.0):
    return Candle(provider, symbol, tf, opened, close, close + .1, close - .1,
                  close, segment, status)


class SyntheticReplayHarnessTests(unittest.TestCase):
    def test_only_authorized_timeframes_are_accepted(self):
        for tf in ("D1", "H4", "H1", "M15"):
            self.assertEqual(len(closed_prefix((bar(tf, 0, tf),), 90000)), 1)
        for tf in ("M5", "M1"):
            with self.assertRaisesRegex(ValueError, "unsupported timeframe"):
                closed_prefix((bar(tf, 0, tf),), 90000)

    def test_open_bar_is_excluded_at_cutoff(self):
        rows = (bar("M15", 0, "s1"), bar("M15", 900, "s1"))
        self.assertEqual([r.opened for r in closed_prefix(rows, 900)], [0])

    def test_prefix_invariance_with_closed_bars(self):
        rows = (bar("M15", 0, "s1", close=1.01),
                bar("M15", 900, "s1", close=1.02),
                bar("H1", 0, "s2", close=1.03))
        evaluator = lambda candles: tuple((r.timeframe, r.opened, r.close) for r in candles)
        assert_prefix_invariant(rows, (900, 1800, 3600), evaluator)

    def test_review_and_rejected_rows_are_excluded_from_denominator(self):
        rows = (bar("M15", 0, "ok"), bar("M15", 0, "review", "REVIEW_REQUIRED"),
                bar("M15", 0, "bad", "REJECTED"))
        counts = inventory_counts(rows, 900)
        self.assertEqual(counts["accepted_rows_denominator"], 1)
        self.assertEqual(counts["review_required_excluded"], 1)
        self.assertEqual(counts["rejected_excluded"], 1)

    def test_dukascopy_scope_cannot_fall_back_to_other_symbols(self):
        row = bar("M15", 0, "other", provider="DUKASCOPY", symbol="EURUSD")
        with self.assertRaisesRegex(ValueError, "Brent/WTI"):
            closed_prefix((row,), 900)

    def test_replay_resets_by_segment_and_keeps_provider_identity(self):
        rows = (bar("M15", 0, "mt5-seg", provider="MT5"),
                bar("M15", 0, "duk-seg", provider="DUKASCOPY", symbol="UKOUSD"))
        result = replay_by_segment(rows, 900, lambda segment: tuple(r.provider for r in segment))
        self.assertEqual(result, {"duk-seg": ("DUKASCOPY",), "mt5-seg": ("MT5",)})

    def test_calibration_and_oos_are_chronological_and_disjoint(self):
        obs = (Observation(date(2026, 1, 1), "cal", 1),
               Observation(date(2026, 1, 2), "oos", 2))
        cal, oos = chronological_split(obs, date(2026, 1, 2))
        self.assertEqual([r.segment_id for r in cal], ["cal"])
        self.assertEqual([r.segment_id for r in oos], ["oos"])

    def test_profiles_must_change_exactly_one_parameter(self):
        baseline = Profile((("threshold", 1.0), ("window", 3.0)))
        candidate = Profile((("threshold", 1.2), ("window", 3.0)))
        self.assertEqual(require_one_parameter_change(baseline, candidate), "threshold")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            require_one_parameter_change(baseline, Profile((("threshold", 1.2), ("window", 4.0))))


if __name__ == "__main__":
    unittest.main()
