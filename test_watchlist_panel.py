"""MarketPanel radar cache: closed-candle rebuild, stale marking, XAUUSD gap."""
import unittest

from motor_smc.servicio import MarketPanel


CUTOFF = 1795508100


class _Notices:
    def setup_status(self, symbol):
        return {}


class MarketPanelWatchlistTests(unittest.TestCase):
    def make_panel(self):
        panel = MarketPanel(notices=_Notices())
        payload = {
            "state": "current",
            "m15_closed": CUTOFF,
            "analysis": {
                "asof": CUTOFF, "status": "WAIT_CONTEXT",
                "ict3": {"mode": "OBSERVE_ONLY_NO_ORDER", "events": [{
                    "event_id": "evt_panel", "symbol": "EURUSD", "direction": -1,
                    "level_name": "PDL", "level": 1.2,
                    "observed_at": CUTOFF - 900, "state_time": CUTOFF - 900,
                    "current_state": "ACCEPTED_BREAK_WAIT_RETEST",
                    "wait_reason": "RETEST_NOT_OBSERVED", "pending_evidence": [],
                    "entry_authorized": False, "observation_windows": [4, 8, 16, 32],
                }]},
            },
        }
        panel.scopes[("EURUSD", "M15")].payload = payload
        return panel

    def test_rebuild_uses_closed_cutoff_and_cache_is_stable(self):
        panel = self.make_panel()
        panel._rebuild_radar(CUTOFF)
        first = panel.watchlist()
        second = panel.watchlist()

        self.assertEqual(first["radar_cutoff_utc"], CUTOFF)
        self.assertEqual(len(first["scenarios"]), 1)
        self.assertEqual(first["scenarios"], second["scenarios"])
        self.assertFalse(first["radar_stale"])
        self.assertTrue(any(gap["symbol"] == "XAUUSD" for gap in first["gaps"]))

    def test_mt5_failure_marks_last_good_radar_stale(self):
        panel = self.make_panel()
        panel._rebuild_radar(CUTOFF)
        panel.scopes[("EURUSD", "M15")].payload["state"] = "stale"
        result = panel.watchlist()

        self.assertTrue(result["radar_stale"])
        self.assertEqual(result["feed_state"], "stale")
        self.assertEqual(len(result["scenarios"]), 1)


if __name__ == "__main__":
    unittest.main()
