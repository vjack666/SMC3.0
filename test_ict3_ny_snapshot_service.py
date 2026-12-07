"""Isolated checks for the server-owned New York scheduler and graph bridge."""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from ict3_rules import VERSION, decision_trace
from motor_smc.grafo_trading import trace
from motor_smc.ny_snapshot import NY, next_run


class NewYorkSchedulerTests(unittest.TestCase):
    def test_schedule_uses_new_york_dst_rules(self):
        winter = next_run(datetime(2026, 11, 30, 8, 15, tzinfo=NY))
        summer = next_run(datetime(2026, 7, 6, 8, 15, tzinfo=NY))
        self.assertEqual((winter.hour, winter.minute, winter.utcoffset().total_seconds()),
                         (8, 16, -18000))
        self.assertEqual((summer.hour, summer.minute, summer.utcoffset().total_seconds()),
                         (8, 16, -14400))

    def test_weekend_advances_to_monday(self):
        due = next_run(datetime(2026, 11, 29, 9, 0, tzinfo=NY))
        self.assertEqual((due.year, due.month, due.day, due.hour, due.minute),
                         (2026, 11, 30, 8, 16))

    def test_active_rule_trace_is_observe_only_and_matches_canonical_rule(self):
        event = {"direction": 1, "current_state": "ACCEPTED_BREAK_WAIT_RETEST"}
        self.assertEqual(trace(event), decision_trace(event) | {
            "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False})
        self.assertEqual(trace(event)["rule"], VERSION)
        self.assertFalse(trace(event)["entry_authorized"])


if __name__ == "__main__":
    unittest.main()
