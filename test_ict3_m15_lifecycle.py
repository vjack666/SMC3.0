"""Regressions for M15-only observation and causal event identity."""
import unittest
from unittest.mock import patch

from ict import closed_frame, daily_break_studies, ict_chart
from ict3_link import (ACCEPTANCE_LOST, EXPANSION, RETESTING, associate_pois,
                       build_ict3_link)
from test_ict3_link import CLOSE, accepted_break, engine_object, m15_frame


class M15LifecycleCorrections(unittest.TestCase):
    def test_open_m15_is_not_eligible_as_a_closed_confirming_candle(self):
        rows = [(0, 1.0, 1.10, 0.90, 1.05),
                (900, 1.05, 1.12, 1.00, 1.11)]
        frame = closed_frame(rows, "M15")
        self.assertEqual(len(frame), 1)
        self.assertEqual(int(frame.iloc[0]["closed"]), 900)

    def test_partial_session_cannot_recreate_a_preexisting_break(self):
        daily = [(0, 1.0, 1.20, 0.90, 1.10),
                 (86400, 1.10, 1.40, 1.0, 1.30)]
        rows = [(86400 + i * 900, 1.25, 1.27, 1.24, 1.26)
                for i in range(15, 26)]
        frame = closed_frame([*rows, (86400 + 26 * 900, 0, 0, 0, 0)], "M15")
        observed = daily_break_studies(daily, frame, 86400 + 26 * 900)
        self.assertEqual(observed, [])

    def test_partial_session_can_detect_new_later_crossing(self):
        daily = [(0, 1.0, 1.20, 0.90, 1.10),
                 (86400, 1.10, 1.40, 1.0, 1.30)]
        closes = [1.25, 1.25, 1.19, 1.25, 1.26]
        rows = [(86400 + (15+i)*900, close, close+0.01, close-0.01, close)
                for i, close in enumerate(closes)]
        frame = closed_frame([*rows, (86400 + 20 * 900, 0, 0, 0, 0)], "M15")
        events = daily_break_studies(daily, frame, 86400 + 20 * 900)
        accepted = [e for e in events if e["state"] == "ACCEPTED_BREAK_WAIT_RETEST"
                    and e["direction"] == 1]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["signal_open"], 86400 + 18 * 900)

    def test_no_poi_still_loses_daily_break_level(self):
        frame = m15_frame(10)
        link = build_ict3_link(accepted_break(), [], frame, CLOSE(9))
        self.assertEqual(link["current_state"], ACCEPTANCE_LOST)
        self.assertEqual(link["transition_history"][0]["at"], CLOSE(4))

    def test_no_poi_ends_at_comparable_32_bar_horizon(self):
        rows = {i: (1.22, 1.23, 1.21, 1.22) for i in range(4, 40)}
        frame = m15_frame(40, rows)
        link = build_ict3_link(accepted_break(), [], frame, CLOSE(39))
        self.assertEqual(link["current_state"], EXPANSION)
        self.assertEqual(link["transition_history"][-1]["at"], CLOSE(35))

    def test_original_causal_poi_kept_when_new_zone_arrives(self):
        frame = m15_frame(12)
        old = engine_object("FVG_M15_549_BULL", "FVG", 1, 1.205, 1.210, 4, 3)
        # Later confirmed zones may reuse the same rolling-window identity;
        # they must not supersede a causal candidate finalized at bar 4.
        new = engine_object("FVG_M15_548_BULL", "FVG", 1, 1.203, 1.209, 5, 3)
        original = associate_pois(accepted_break(), [old], frame, CLOSE(4))
        updated = associate_pois(accepted_break(), [old, new], frame, CLOSE(11))
        self.assertEqual(original["primary_poi_key"], updated["primary_poi_key"])
        self.assertEqual(updated["primary_poi"], old.id)

    def test_poi_key_does_not_depend_on_rolling_zone_id(self):
        frame = m15_frame(12)
        a = engine_object("FVG_M15_549_BULL", "FVG", 1, 1.205, 1.210, 3, 3)
        b = engine_object("FVG_M15_548_BULL", "FVG", 1, 1.205, 1.210, 3, 3)
        x = associate_pois(accepted_break(), [a], frame, CLOSE(11))
        y = associate_pois(accepted_break(), [b], frame, CLOSE(11))
        self.assertEqual(x["primary_poi_key"], y["primary_poi_key"])

    def test_missing_acceptance_bar_does_not_invent_historical_state(self):
        frame = m15_frame(12)
        event = accepted_break(accept_open=99999999, accept_time=99999999)
        link = build_ict3_link(event, [], frame, CLOSE(11))
        self.assertEqual(link["current_state"], "EVENT_HISTORY_UNAVAILABLE")

    def test_m15_chart_never_loads_m5_m1(self):
        payload = {"ict3": {"events": [{"current_state": RETESTING}]}}
        with patch("ict.workspace_key"), patch("ict.MT5_SYMBOLS", {"EURUSD"}), \
             patch("ict.read_bars", return_value=object()) as read, \
             patch("ict.analyze_bars", return_value=payload):
            output = ict_chart(None, "EURUSD", "M15", 100000)
        self.assertEqual(read.call_args.args[2], ("D1", "H4", "H1", "M15"))
        self.assertFalse(output["ict3"]["load"]["m5_loaded"])
        self.assertFalse(output["ict3"]["events"][0]["entry_authorized"])

    def test_unsupported_m5_view_is_disabled_without_loading(self):
        with patch("ict.workspace_key"), patch("ict.MT5_SYMBOLS", {"EURUSD"}), \
             patch("ict.read_bars") as read:
            output = ict_chart(None, "EURUSD", "M5", 100000)
        self.assertFalse(output["enabled"])
        read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
