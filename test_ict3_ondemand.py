import unittest
from unittest.mock import patch

import ict


class ActiveTimeframeRequestTests(unittest.TestCase):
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

    def test_base_analysis_requests_only_closed_profile_timeframes(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            return self.base_source()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars",
                          return_value=self.result_with_state("ACCEPTED_BREAK_WAIT_RETEST")):
            ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)

        self.assertEqual(calls, [("D1", "H4", "H1", "M15")])

    def test_m15_retest_does_not_trigger_lower_timeframe_request(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            return self.base_source()

        result = self.result_with_state("RETESTING_POI")
        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=result):
            returned = ict.ict_chart({}, "EURUSD", "M15", 1_700_000_000)

        self.assertIs(returned, result)
        self.assertEqual(calls, [("D1", "H4", "H1", "M15")])
        self.assertEqual(result["ict3"]["events"][0]["current_state"], "RETESTING_POI")


if __name__ == "__main__":
    unittest.main()
