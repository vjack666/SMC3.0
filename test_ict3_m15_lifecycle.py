"""Regressions for M15-only causal event and POI lifecycle."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from ict import closed_frame, daily_break_studies, ict3_payload, ict_chart
from ict3_link import (
    ACCEPTANCE_LOST, EXPANSION, POI_INVALID, RETESTING,
    associate_pois, build_ict3_link,
)

T0 = 1_700_000_000
M15 = 900
BAR = lambda index: T0 + index * M15
CLOSE = lambda index: BAR(index) + M15


def accepted_break(**changes):
    event = {
        "event_id": "evt_link_test",
        "state": "ACCEPTED_BREAK_WAIT_RETEST",
        "direction": 1,
        "level_name": "PDH",
        "level": 1.20,
        "signal_open": BAR(2),
        "signal_close": CLOSE(2),
        "accept_open": BAR(3),
        "accept_time": CLOSE(3),
        "observed_at": CLOSE(3),
        "state_time": CLOSE(3),
    }
    event.update(changes)
    return event


def m15_frame(count, overrides=None):
    overrides = overrides or {}
    rows = []
    for index in range(count):
        open_, high, low, close = overrides.get(
            index, (1.10, 1.101, 1.099, 1.100))
        rows.append({
            "opened": BAR(index),
            "closed": CLOSE(index),
            "time": pd.Timestamp(CLOSE(index), unit="s", tz="UTC"),
            "open": open_, "high": high, "low": low, "close": close,
        })
    return pd.DataFrame(rows)


def engine_object(zone_id, kind, direction, low, high,
                  confirmation_index, impulse_index):
    return SimpleNamespace(
        id=zone_id,
        origin_tf="M15",
        type=SimpleNamespace(value=kind),
        direction=direction,
        zone_low=low,
        zone_high=high,
        confirmation_time=pd.Timestamp(
            CLOSE(confirmation_index), unit="s", tz="UTC"),
        confirmation_bar=confirmation_index,
        meta={"middle_bar" if kind == "FVG" else "followthrough":
              impulse_index},
    )


class M15LifecycleCorrections(unittest.TestCase):
    def test_partial_session_does_not_recreate_a_preexisting_break(self):
        daily = [(0, 1.0, 1.20, 0.90, 1.10),
                 (86400, 1.10, 1.40, 1.0, 1.30)]
        rows = [(86400 + i * 900, 1.25, 1.27, 1.24, 1.26)
                for i in range(15, 26)]
        frame = closed_frame(
            [*rows, (86400 + 26 * 900, 0, 0, 0, 0)], "M15")
        observed = daily_break_studies(
            daily, frame, 86400 + 26 * 900)
        self.assertEqual(observed, [])

    def test_partial_session_detects_a_new_later_crossing(self):
        daily = [(0, 1.0, 1.20, 0.90, 1.10),
                 (86400, 1.10, 1.40, 1.0, 1.30)]
        closes = [1.25, 1.25, 1.19, 1.25, 1.26]
        rows = [(86400 + (15 + i) * 900, close,
                 close + 0.01, close - 0.01, close)
                for i, close in enumerate(closes)]
        frame = closed_frame(
            [*rows, (86400 + 20 * 900, 0, 0, 0, 0)], "M15")
        events = daily_break_studies(daily, frame, 86400 + 20 * 900)
        accepted = [event for event in events
                    if event["state"] == "ACCEPTED_BREAK_WAIT_RETEST"
                    and event["direction"] == 1]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["signal_open"], 86400 + 18 * 900)

    def test_no_poi_still_loses_the_daily_break_level(self):
        frame = m15_frame(10)
        link = build_ict3_link(accepted_break(), [], frame, CLOSE(9))
        self.assertEqual(link["current_state"], ACCEPTANCE_LOST)
        self.assertEqual(link["transition_history"][0]["at"], CLOSE(4))
        self.assertEqual(link["state_time"], CLOSE(4))

    def test_no_poi_ends_at_the_comparable_32_bar_horizon(self):
        rows = {index: (1.22, 1.23, 1.21, 1.22) for index in range(4, 40)}
        frame = m15_frame(40, rows)
        link = build_ict3_link(accepted_break(), [], frame, CLOSE(39))
        self.assertEqual(link["current_state"], EXPANSION)
        self.assertEqual(link["transition_history"][-1]["at"], CLOSE(35))
        self.assertEqual(link["state_time"], CLOSE(35))

    def test_original_causal_poi_kept_when_new_zone_arrives(self):
        frame = m15_frame(12)
        original_zone = engine_object(
            "FVG_M15_549_BULL", "FVG", 1, 1.205, 1.210, 4, 3)
        later_zone = engine_object(
            "FVG_M15_548_BULL", "FVG", 1, 1.203, 1.209, 5, 3)
        original = associate_pois(
            accepted_break(), [original_zone], frame, CLOSE(4))
        updated = associate_pois(
            accepted_break(), [original_zone, later_zone], frame, CLOSE(11))
        self.assertEqual(original["primary_poi_key"], updated["primary_poi_key"])
        self.assertEqual(updated["primary_poi"], original_zone.id)
        self.assertEqual(
            updated["primary_poi_snapshot"]["low"],
            original_zone.zone_low)

    def test_retest_then_poi_invalidation_updates_state_time_once(self):
        frame = m15_frame(7, {
            4: (1.212, 1.216, 1.211, 1.214),
            5: (1.214, 1.216, 1.209, 1.215),
            6: (1.205, 1.208, 1.198, 1.199),
        })
        zone = engine_object(
            "FVG_M15_4_BULL", "FVG", 1, 1.206, 1.210, 4, 3)
        link = build_ict3_link(
            accepted_break(), [zone], frame, CLOSE(6))
        self.assertEqual(
            [transition["to"] for transition in link["transition_history"]],
            [RETESTING, POI_INVALID])
        self.assertEqual(link["retest_at"], CLOSE(5))
        self.assertEqual(link["state_time"], CLOSE(6))

    def test_bullish_poi_confirmation_bar_acceptance_loss_precedes_later_retest(self):
        frame = m15_frame(6, {
            4: (1.202, 1.203, 1.197, 1.198),
            5: (1.207, 1.211, 1.204, 1.208),
        })
        zone = engine_object(
            "FVG_M15_4_BULL", "FVG", 1, 1.205, 1.210, 4, 3)
        link = build_ict3_link(
            accepted_break(), [zone], frame, CLOSE(5))

        self.assertEqual(link["current_state"], ACCEPTANCE_LOST)
        self.assertEqual(link["transition_history"], [{
            "from": "ACCEPTED_BREAK_WAIT_RETEST",
            "to": ACCEPTANCE_LOST,
            "at": CLOSE(4),
            "reason": "m15_close_back_inside_level_before_retest",
        }])
        self.assertIsNone(link["retest_at"])

    def test_bearish_poi_confirmation_bar_acceptance_loss_precedes_later_retest(self):
        frame = m15_frame(6, {
            3: (1.228, 1.229, 1.222, 1.224),
            4: (1.229, 1.234, 1.228, 1.232),
            5: (1.223, 1.225, 1.216, 1.219),
        })
        zone = engine_object(
            "FVG_M15_4_BEAR", "FVG", -1, 1.210, 1.220, 4, 3)
        event = accepted_break(
            direction=-1, level_name="PDL", level=1.230)
        link = build_ict3_link(event, [zone], frame, CLOSE(5))

        self.assertEqual(link["current_state"], ACCEPTANCE_LOST)
        self.assertEqual(link["transition_history"], [{
            "from": "ACCEPTED_BREAK_WAIT_RETEST",
            "to": ACCEPTANCE_LOST,
            "at": CLOSE(4),
            "reason": "m15_close_back_inside_level_before_retest",
        }])
        self.assertIsNone(link["retest_at"])

    def test_poi_key_does_not_depend_on_rolling_zone_id(self):
        frame = m15_frame(12)
        first = engine_object(
            "FVG_M15_549_BULL", "FVG", 1, 1.205, 1.210, 3, 3)
        second = engine_object(
            "FVG_M15_548_BULL", "FVG", 1, 1.205, 1.210, 3, 3)
        first_link = associate_pois(accepted_break(), [first], frame, CLOSE(11))
        second_link = associate_pois(accepted_break(), [second], frame, CLOSE(11))
        self.assertEqual(first_link["primary_poi_key"],
                         second_link["primary_poi_key"])

    def test_missing_acceptance_bar_does_not_invent_history(self):
        frame = m15_frame(12)
        event = accepted_break(
            accept_open=9_999_999_999, accept_time=9_999_999_999)
        link = build_ict3_link(event, [], frame, CLOSE(11))
        self.assertEqual(link["current_state"], "EVENT_HISTORY_UNAVAILABLE")
        self.assertEqual(link["state_time"], CLOSE(11))

    def test_payload_state_time_tracks_latest_causal_transition(self):
        frame = m15_frame(10)
        payload = ict3_payload(
            [accepted_break()], [], frame, CLOSE(9))["events"][0]
        self.assertEqual(payload["current_state"], ACCEPTANCE_LOST)
        self.assertEqual(payload["state_time"], CLOSE(4))

    def test_m15_chart_never_requests_lower_timeframes(self):
        with patch("ict.workspace_key"), \
             patch("ict.MT5_SYMBOLS", {"EURUSD"}), \
             patch("ict.read_bars", return_value=object()) as read, \
             patch("ict.analyze_bars", return_value={"enabled": True}):
            ict_chart(None, "EURUSD", "M15", 100000)
        self.assertEqual(read.call_args.args[2], ("D1", "H4", "H1", "M15"))

    def test_unsupported_m5_view_is_disabled_without_loading(self):
        with patch("ict.workspace_key"), \
             patch("ict.MT5_SYMBOLS", {"EURUSD"}), \
             patch("ict.read_bars") as read:
            output = ict_chart(None, "EURUSD", "M5", 100000)
        self.assertFalse(output["enabled"])
        read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
