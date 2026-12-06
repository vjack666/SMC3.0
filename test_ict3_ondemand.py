import unittest
from unittest.mock import patch

import ict


class M15OnlyLoadTests(unittest.TestCase):
    @staticmethod
    def result_with_state(state):
        return {
            "enabled": True,
            "source": ict.REVISION,
            "ict3": {
                "schema_version": "0.2-research",
                "mode": "OBSERVE_ONLY_NO_ORDER",
                "events": [{"current_state": state, "event_id": "evt_test",
                            "entry_authorized": False}],
            },
        }

    def base_source(self):
        return (2, 0.01, {tf: () for tf in ict.PROFILE}, ())

    def test_no_lower_load_when_no_m15_retest(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            self.assertEqual(tuple(frames), ict.PROFILE)
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "workspace_key"), \
             patch.object(ict, "MT5_SYMBOLS", {"EURUSD"}), \
             patch.object(ict, "analyze_bars", return_value=self.result_with_state("ACCEPTED_BREAK_WAIT_RETEST")):
            result = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0], ict.PROFILE)
        self.assertEqual(result["ict3"]["load"]["load_reason"],
                         "M15_ONLY_LOWER_TIMEFRAMES_DISABLED")
        self.assertFalse(result["ict3"]["load"]["m5_loaded"])
        self.assertFalse(result["ict3"]["load"]["m1_loaded"])

    def test_retest_never_triggers_lower_load_or_fallback(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            self.assertEqual(tuple(frames), ict.PROFILE)
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "workspace_key"), \
             patch.object(ict, "MT5_SYMBOLS", {"EURUSD"}), \
             patch.object(ict, "analyze_bars", return_value=self.result_with_state("RETESTING_POI")):
            result = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)
        self.assertEqual(calls, [ict.PROFILE])
        event = result["ict3"]["events"][0]
        self.assertIs(event["entry_authorized"], False)
        self.assertNotIn("confirmation_state", event)
        self.assertNotIn("m5_structure_kind", event)
        self.assertFalse(result["ict3"]["load"]["m5_loaded"])
        self.assertFalse(result["ict3"]["load"]["m1_loaded"])


if __name__ == "__main__":
    unittest.main()
