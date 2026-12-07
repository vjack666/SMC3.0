import unittest
from unittest.mock import patch

import ict


class OnDemandLowerLoadTests(unittest.TestCase):
    @staticmethod
    def result_with_state(state):
        return {
            "enabled": True,
            "source": ict.REVISION,
            "ict3": {
                "schema_version": "0.3-m15",
                "mode": "OBSERVE_ONLY_NO_ORDER",
                "authority_timeframes": ["D1", "H4", "H1", "M15"],
                "load": {
                    "frames": ["D1", "H4", "H1", "M15"],
                    "load_reason": "SUPPORTED_PROFILE_LOADED",
                },
                "events": [{"current_state": state, "event_id": "evt_test",
                            "entry_authorized": False, "mode": "OBSERVE_ONLY_NO_ORDER",
                            "pending_evidence": [],
                            "wait_reason": "OBSERVATION_ONLY"}],
            },
        }

    def base_source(self):
        return (2, 0.01, {tf: () for tf in ict.PROFILE}, ())

    def test_no_load_when_no_m15_retest(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=self.result_with_state("ACCEPTED_BREAK_WAIT_RETEST")):
            result = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)
        self.assertEqual(calls, [ict.PROFILE])
        self.assertEqual(result["ict3"]["load"]["load_reason"], "SUPPORTED_PROFILE_LOADED")

    def test_retest_remains_observation_only_without_lower_timeframe_load(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=self.result_with_state("RETESTING_POI")):
            result = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)
        self.assertEqual(calls, [ict.PROFILE])
        event = result["ict3"]["events"][0]
        self.assertFalse(event["entry_authorized"])
        self.assertEqual(event["wait_reason"], "OBSERVATION_ONLY")
        disallowed = {
            "confirmation_state", "defense_at", "m5_structure_kind", "m1_structure_kind",
            "stop_basis", "stop_price", "target_policy_status", "target_price",
            "target_price_2", "target_liquidity", "expiry", "expiry_at", "expiry_utc",
        }
        self.assertFalse(disallowed.intersection(event))
        self.assertEqual(result["ict3"]["load"]["load_reason"], "SUPPORTED_PROFILE_LOADED")

    def test_lower_timeframe_failure_is_not_requested_or_reported(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=self.result_with_state("RETESTING_POI")):
            result = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)
        self.assertEqual(calls, [ict.PROFILE])
        self.assertEqual(result["ict3"]["load"]["load_reason"], "SUPPORTED_PROFILE_LOADED")

    def test_ict_chart_rejects_minute_frames_before_reading_mt5(self):
        for frame in ("M1", "M5"):
            with self.subTest(frame=frame), patch.object(ict, "read_bars") as reader:
                with self.assertRaisesRegex(ValueError, "Marco temporal no soportado"):
                    ict.ict_chart({}, "EURUSD", frame)
                reader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
