import http.client
import json
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fvg_context import zone_evidence
import ict
import diario
from smc import Handler, LOCAL, LocalServer
import smc

CUTOFF = 1795521600


class FvgLifecycleTests(unittest.TestCase):
    @staticmethod
    def bars(prices):
        return [SimpleNamespace(opened=3600 * i, closed=3600 * (i + 1), low=lo, high=hi, close=close)
                for i, (lo, hi, close) in enumerate([(8, 10, 9), (10, 16, 15), (14, 20, 17), *prices])]

    @staticmethod
    def evaluate(bars, direction=1):
        return zone_evidence({"low": 10, "high": 14, "direction": direction}, 2, bars, 3600, 2)

    def test_formation_touch_partial_rx_fill_and_adverse_close_are_distinct(self):
        prices = [(14, 16, 15), (12, 16, 13), (14.5, 17, 16), (10, 15, 10), (9, 13, 9)]
        states = [self.evaluate(self.bars(prices[:n])) for n in range(6)]
        self.assertEqual([s["state"] for s in states], ["UNTOUCHED", "TOUCHED", "PARTIALLY_MITIGATED",
                         "PARTIALLY_MITIGATED", "FULLY_FILLED", "CLOSED_THROUGH"])
        self.assertEqual(states[2]["remaining"], {"low": 10, "high": 12})
        self.assertEqual(states[2]["mitigated_fraction"], .5)
        self.assertIsNone(states[2]["reaction"])
        self.assertEqual(states[3]["reaction"], {"return_at": 14400, "directional_exit_at": 21600})
        self.assertEqual(states[5]["full_fill_at"], 25200)
        self.assertEqual(states[5]["closed_through_at"], 28800)
        self.assertEqual(states[5]["reaction"], states[3]["reaction"])
        self.assertIsNone(states[5]["remaining"])

    def test_bearish_mirrors_depth_and_does_not_count_formation(self):
        state = self.evaluate(self.bars([(6, 11, 9)]), direction=-1)
        self.assertEqual(state["state"], "PARTIALLY_MITIGATED")
        self.assertEqual(state["remaining"], {"low": 11, "high": 14})
        self.assertEqual(state["first_touch_at"], 14400)

    def test_gap_past_box_cannot_prove_touch_or_fill_and_does_not_reactivate(self):
        state = self.evaluate(self.bars([(5, 9, 7), (8, 12, 11)]))
        self.assertEqual(state["state"], "CLOSED_THROUGH")
        self.assertEqual(state["gap_past_at"], 14400)
        self.assertEqual(state["closed_through_at"], 14400)
        self.assertEqual(state["first_touch_at"], 18000)
        self.assertIsNone(state["remaining"])
        self.assertIsNone(state["reaction"])
        incomplete = self.evaluate(self.bars([(5, 9, 7)]))
        self.assertIsNone(incomplete["first_touch_at"])
        self.assertIsNone(incomplete["full_fill_at"])

    def test_noncontiguous_formation_is_historical_only(self):
        bars = self.bars([])
        bars[2].opened += 7200
        got = self.evaluate(bars)
        self.assertTrue(got["formed_across_data_gap"])
        self.assertIsNone(got["remaining"])


class HttpTests(unittest.TestCase):
    def test_old_fvg_visible_to_m15_and_chart_without_lookahead(self):
        # H1 formation is >48 hours old at cutoff. A recent H1 far-edge wick
        # and later adverse close should not remove it from M15 or H1 output.
        def fixture(future_price):
            hist = {}
            for tf in ict.PROFILE:
                d = ict.SECONDS[tf]
                hist[tf] = [(CUTOFF + i * d, 112., 113., 111., 112.) for i in range(-65, 1)]
            h1 = hist["H1"]
            o = h1[4][0]
            h1[4:9] = [(o+i*3600, *values) for i, values in enumerate([
                (109., 110., 108., 109.), (111., 113., 110., 112.), (113., 116., 114., 115.),
                (115., 116., 110., 111.), (111., 112., 109., 109.5)])]
            o = hist["M15"][-2][0]
            hist["M15"][-2] = (o, 111., 115., 110.5, 112.)
            hist["M15"][-1] = (o+900, future_price, future_price, future_price, future_price)
            return 2, .01, {tf: tuple(rows) for tf, rows in hist.items()}, ()

        server = LocalServer(("127.0.0.1", 0), Handler, market=None, notify=False)
        runner = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
        runner.start()

        def read(tf, future_price):
            conn = http.client.HTTPConnection(*server.server_address, timeout=10)
            try:
                with patch.object(ict, "read_bars", return_value=fixture(future_price)), \
                        patch.object(smc, "config", return_value={"login": 1, "server": "test"}):
                    conn.request("GET", f"/api/ict?symbol=EURUSD&tf={tf}&at={CUTOFF}", headers={"Host": LOCAL})
                    response = conn.getresponse()
                    payload = json.loads(response.read())
                    self.assertEqual(response.status, 200, payload)
                    return payload
            finally:
                conn.close()

        try:
            m15 = read("M15", 1.)
            h1 = read("H1", 1.)
            self.assertEqual(m15["fvg_context"], read("M15", 3000.)["fvg_context"])
            self.assertEqual(m15["fvg_context"], h1["fvg_context"])
            ctx = m15["fvg_context"]
            self.assertEqual(ctx["mode"], "OBSERVE_ONLY_NO_ORDER")
            self.assertEqual(ctx["reference"]["price"], 112)
            self.assertEqual(ctx["reference"]["closed_at"], CUTOFF)
            fvg = next(z for z in ctx["by_tf"]["H1"]["inside_original"] if (z["low"], z["high"]) == (110, 114))
            self.assertGreater(fvg["age_mt5_seconds"], 48 * 3600)
            self.assertTrue(fvg["reference_candle_overlaps_original"])
            self.assertTrue(fvg["inside_original"])
            self.assertFalse(fvg["inside_remaining"])
            self.assertEqual(fvg["lifecycle"]["state"], "CLOSED_THROUGH")
            self.assertEqual(fvg["lifecycle"]["closed_through_at"], fvg["confirmed"] + 7200)
            self.assertEqual(next(m for m in h1["marks"] if m["id"] == fvg["id"])["lifecycle"], fvg["lifecycle"])
        finally:
            server.shutdown()
            server.server_close()
            runner.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
