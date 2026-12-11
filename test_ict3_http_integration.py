"""Integración HTTP de ``GET /api/ict`` sin MT5, credenciales ni escrituras.

Se levanta un ``LocalServer`` propio en un puerto efímero; el servidor de
producción nunca se contacta. Las lecturas de MT5 se sustituyen por fixtures.
"""
import http.client
import json
import threading
import unittest
from unittest.mock import patch

import diario
import ict
import smc
from ict3_confirm import MODE
from motor_smc.instrumentos import ALERT_SYMBOLS
from motor_smc.servicio import MarketPanel
from smc import LOCAL, Handler, LocalServer
from test_ict3_confirm import RETEST, make_event
from test_ict3_causality import forbidden_keys

CUTOFF = 1_700_000_000
EXPECTED_PROFILE = ("D1", "H4", "H1", "M15")


def m15_event(symbol, event_id, state):
    retest_at = RETEST if state == "RETESTING_POI" else None
    event = make_event(state=state, event_id=event_id, retest_at=retest_at)
    event.update({
        "symbol": symbol,
        "state_time": retest_at or event["accept_time"],
        "pending_evidence": [] if retest_at else ["RETEST_NOT_OBSERVED"],
        "wait_reason": "OBSERVATION_ONLY" if retest_at else "RETEST_NOT_OBSERVED",
        "mode": MODE,
    })
    return event


def m15_payload(events):
    return {
        "enabled": True,
        "mode": MODE,
        "ict3": {
            "schema_version": "0.2-research",
            "mode": MODE,
            "authority_timeframes": list(EXPECTED_PROFILE),
            "events": events,
            "load": {
                "m5_loaded": False,
                "m1_loaded": False,
                "last_closed_m5": None,
                "last_closed_m1": None,
                "coverage": {
                    "m5_bars_closed": 0,
                    "m1_bars_closed": 0,
                    "m5_first_closed": None,
                    "m1_first_closed": None,
                    "events_requested": 0,
                },
                "load_reason": "NOT_USED_M15_AUTHORITY",
            },
        },
    }


class Ict3HttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = LocalServer(("127.0.0.1", 0), Handler, market=None, notify=False)
        cls.host = str(cls.server.server_address[0])
        cls.port = int(cls.server.server_address[1])
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      kwargs={"poll_interval": 0.01}, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def get(self, path):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            with patch.object(smc, "config", return_value={}):
                conn.request("GET", path, headers={"Host": LOCAL})
                response = conn.getresponse()
                return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    @staticmethod
    def assert_observe_only(payload):
        forbidden = forbidden_keys(payload)
        assert not forbidden, "claves prohibidas: " + repr(forbidden)
        assert payload["ict3"]["mode"] == MODE
        assert payload.get("mode", MODE) == MODE
        for event in payload["ict3"]["events"]:
            assert event["entry_authorized"] is False
            assert event["mode"] == MODE

    def test_get_api_ict_for_eurusd_gbpjpy_and_us30(self):
        reads = []

        def fake_read(settings, symbol, frames):
            reads.append((symbol, tuple(frames)))
            return (2, 0.01, {tf: () for tf in frames}, ())

        def fake_analyze(symbol, frame, source, cutoff=None):
            return m15_payload([
                m15_event(symbol, "evt_" + symbol, "RETESTING_POI")
            ])

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", side_effect=fake_analyze):
            for symbol in ALERT_SYMBOLS:
                with self.subTest(symbol=symbol):
                    status, headers, body = self.get(
                        f"/api/ict?symbol={symbol}&tf=M15&at={CUTOFF}")
                    self.assertEqual(status, 200)
                    self.assertEqual(headers.get("Cache-Control"), "no-store")
                    self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
                    payload = json.loads(body)
                    self.assert_observe_only(payload)
                    event = payload["ict3"]["events"][0]
                    self.assertEqual(event["symbol"], symbol)
                    self.assertEqual(event["current_state"], "RETESTING_POI")
                    self.assertEqual(event["primary_poi"], "z1")
                    load = payload["ict3"]["load"]
                    self.assertFalse(load["m5_loaded"])
                    self.assertFalse(load["m1_loaded"])
                    self.assertIsNone(load["last_closed_m5"])
                    self.assertIsNone(load["last_closed_m1"])
                    self.assertEqual(load["load_reason"], "NOT_USED_M15_AUTHORITY")
        self.assertEqual(
            reads,
            [(symbol, EXPECTED_PROFILE) for symbol in ALERT_SYMBOLS],
        )

    def test_http_uses_m15_profile_before_retest(self):
        reads = []

        def fake_read(settings, symbol, frames):
            reads.append(tuple(frames))
            return (2, 0.01, {tf: () for tf in frames}, ())

        analyzed = m15_payload([
            m15_event("EURUSD", "event-before-retest", "ACCEPTED_BREAK_WAIT_RETEST")
        ])
        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=analyzed):
            status, _, body = self.get(f"/api/ict?symbol=EURUSD&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assert_observe_only(payload)
        self.assertEqual(reads, [EXPECTED_PROFILE])
        self.assertEqual(payload["ict3"]["load"]["load_reason"],
                         "NOT_USED_M15_AUTHORITY")
        self.assertFalse(payload["ict3"]["load"]["m5_loaded"])
        self.assertFalse(payload["ict3"]["load"]["m1_loaded"])

    def test_http_retest_does_not_read_lower_timeframes_or_change_poi(self):
        reads = []
        original_poi = "z1"

        def fake_read(settings, symbol, frames):
            reads.append(tuple(frames))
            return (2, 0.01, {tf: () for tf in frames}, ())

        event = m15_event("GBPJPY", "event-after-retest", "RETESTING_POI")
        event["primary_poi"] = original_poi
        analyzed = m15_payload([event])
        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=analyzed):
            status, _, body = self.get(f"/api/ict?symbol=GBPJPY&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assert_observe_only(payload)
        self.assertEqual(reads, [EXPECTED_PROFILE])
        event = payload["ict3"]["events"][0]
        self.assertEqual(event["current_state"], "RETESTING_POI")
        self.assertEqual(event["primary_poi"], original_poi)
        self.assertEqual(payload["ict3"]["load"]["load_reason"],
                         "NOT_USED_M15_AUTHORITY")
        self.assertFalse(payload["ict3"]["load"]["m5_loaded"])
        self.assertFalse(payload["ict3"]["load"]["m1_loaded"])

    def test_http_m15_read_error_is_explicit_without_lower_timeframe_fallback(self):
        reads = []

        def fake_read(settings, symbol, frames):
            reads.append(tuple(frames))
            raise RuntimeError("MT5 sin historial M15")

        with patch.object(ict, "read_bars", side_effect=fake_read):
            status, _, body = self.get(f"/api/ict?symbol=US30&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 503)
        payload = json.loads(body)
        self.assertEqual(payload, {"error": "MT5 sin historial M15"})
        self.assertEqual(reads, [EXPECTED_PROFILE])
        self.assertNotIn("ict3", payload)

    def test_chart_and_market_reject_unsupported_frames_before_mt5(self):
        panel = MarketPanel()
        previous_market = self.server.market
        self.server.market = panel
        try:
            with patch.object(diario, "connection") as connection, \
                 patch.object(diario.mt5, "symbol_info") as symbol_info, \
                 patch.object(diario.mt5, "copy_rates_from_pos") as rates:
                for frame in ("M1", "M5", "H2"):
                    for endpoint in ("chart", "market"):
                        with self.subTest(frame=frame, endpoint=endpoint):
                            status, _, body = self.get(
                                f"/api/{endpoint}?symbol=EURUSD&tf={frame}")
                            self.assertEqual(status, 400)
                            self.assertIn("D1, H4, H1 o M15", json.loads(body)["error"])
                    with self.assertRaises(ValueError):
                        diario.chart({}, "EURUSD", frame)
                    with self.assertRaises(ValueError):
                        panel.read("EURUSD", frame)
                connection.assert_not_called()
                symbol_info.assert_not_called()
                rates.assert_not_called()
                self.assertEqual(panel.scopes, {})
        finally:
            self.server.market = previous_market

    def test_chart_and_market_accept_each_active_frame(self):
        panel = MarketPanel()
        previous_market = self.server.market
        self.server.market = panel
        try:
            with patch.object(smc, "chart", return_value={"digits": 5, "rows": []}) as chart:
                for frame in EXPECTED_PROFILE:
                    with self.subTest(frame=frame):
                        status, _, body = self.get(f"/api/chart?symbol=EURUSD&tf={frame}")
                        self.assertEqual(status, 200)
                        self.assertEqual(json.loads(body)["rows"], [])
                        chart.assert_called_with({}, "EURUSD", frame)
                        status, _, body = self.get(f"/api/market?symbol=EURUSD&tf={frame}")
                        self.assertEqual(status, 200)
                        self.assertEqual(json.loads(body)["state"], "loading")
                        self.assertIn(("EURUSD", frame), panel.scopes)
        finally:
            self.server.market = previous_market

    def test_historical_workspace_keys_remain_readable(self):
        for frame in ("M1", "M5"):
            self.assertEqual(diario.workspace_key("EURUSD", frame), f"EURUSD/{frame}")


if __name__ == "__main__":
    unittest.main()
