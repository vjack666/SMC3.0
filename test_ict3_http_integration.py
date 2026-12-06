"""Integración HTTP de ``GET /api/ict`` sin MT5, credenciales ni escrituras.

Se levanta un ``LocalServer`` propio en un puerto efímero; el servidor de
producción nunca se contacta. Las lecturas de MT5 se sustituyen por fixtures.
"""
import http.client
import json
import threading
import unittest
from unittest.mock import patch

import ict
import smc
from ict3_confirm import MODE
from motor_smc.instrumentos import ALERT_SYMBOLS
from smc import LOCAL, Handler, LocalServer
from test_ict3_causality import forbidden_keys

CUTOFF = 1_700_000_000


def m15_payload(event_id, symbol, state="ACCEPTED_BREAK_WAIT_RETEST"):
    return {
        "enabled": True,
        "ict3_breaks": [],
        "ict3": {
            "schema_version": "0.2-research",
            "execution_timeframe": "M15",
            "mode": MODE,
            "events": [{
                "event_id": event_id,
                "symbol": symbol,
                "current_state": state,
                "execution_timeframe": "M15",
                "mode": MODE,
                "entry_authorized": False,
                "pending_evidence": [],
            }],
            "load": {
                "m5_loaded": False,
                "m1_loaded": False,
                "last_closed_m5": None,
                "last_closed_m1": None,
                "coverage": {},
                "load_reason": "M15_ONLY_LOWER_TIMEFRAMES_DISABLED",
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
        calls = []

        def fake_chart(settings, symbol, frame, cutoff=None):
            calls.append((symbol, frame, cutoff))
            return m15_payload("evt_" + symbol, symbol)

        with patch.object(smc, "config", return_value={}), \
             patch.object(smc, "ict_chart", side_effect=fake_chart):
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
                    load = payload["ict3"]["load"]
                    self.assertFalse(load["m5_loaded"])
                    self.assertFalse(load["m1_loaded"])
                    self.assertEqual(load["load_reason"],
                                     "M15_ONLY_LOWER_TIMEFRAMES_DISABLED")
                    self.assertNotIn("confirmation_state", event)
        self.assertEqual(calls, [(symbol, "M15", CUTOFF) for symbol in ALERT_SYMBOLS])

    def test_http_does_not_read_lower_timeframes_without_retest(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            self.assertEqual(tuple(frames), ict.PROFILE)
            return (2, 0.01, {tf: () for tf in ict.PROFILE}, ())

        analyzed = m15_payload("e", "EURUSD")
        with patch.object(smc, "config", return_value={}), \
             patch.object(smc, "ict_chart", side_effect=ict.ict_chart), \
             patch.object(ict, "workspace_key"), \
             patch.object(ict, "MT5_SYMBOLS", {"EURUSD"}), \
             patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=analyzed):
            status, _, body = self.get(f"/api/ict?symbol=EURUSD&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assert_observe_only(payload)
        self.assertEqual(len(calls), 1)
        self.assertEqual(payload["ict3"]["load"]["load_reason"],
                         "M15_ONLY_LOWER_TIMEFRAMES_DISABLED")
        self.assertFalse(payload["ict3"]["load"]["m5_loaded"])

    def test_http_retest_does_not_trigger_lower_timeframe_reads(self):
        calls = []

        def fake_read(settings, symbol, frames):
            calls.append(tuple(frames))
            self.assertEqual(tuple(frames), ict.PROFILE)
            return (2, 0.01, {tf: () for tf in ict.PROFILE}, ())

        analyzed = m15_payload("e", "GBPJPY", "RETESTING_POI")
        with patch.object(smc, "config", return_value={}), \
             patch.object(smc, "ict_chart", side_effect=ict.ict_chart), \
             patch.object(ict, "workspace_key"), \
             patch.object(ict, "MT5_SYMBOLS", {"GBPJPY"}), \
             patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=analyzed):
            status, _, body = self.get(f"/api/ict?symbol=GBPJPY&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assert_observe_only(payload)
        self.assertEqual(calls, [ict.PROFILE])
        self.assertEqual(payload["ict3"]["load"]["load_reason"],
                         "M15_ONLY_LOWER_TIMEFRAMES_DISABLED")
        event = payload["ict3"]["events"][0]
        self.assertNotIn("confirmation_state", event)
        self.assertIs(event["entry_authorized"], False)

    def test_http_has_no_lower_timeframe_fallback_on_retest(self):
        def fake_read(settings, symbol, frames):
            self.assertEqual(tuple(frames), ict.PROFILE)
            return (2, 0.01, {tf: () for tf in ict.PROFILE}, ())

        analyzed = m15_payload("e", "US30", "RETESTING_POI")
        with patch.object(smc, "config", return_value={}), \
             patch.object(smc, "ict_chart", side_effect=ict.ict_chart), \
             patch.object(ict, "workspace_key"), \
             patch.object(ict, "MT5_SYMBOLS", {"US30"}), \
             patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=analyzed):
            status, _, body = self.get(f"/api/ict?symbol=US30&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assert_observe_only(payload)
        self.assertEqual(payload["ict3"]["load"]["load_reason"],
                         "M15_ONLY_LOWER_TIMEFRAMES_DISABLED")
        event = payload["ict3"]["events"][0]
        self.assertNotIn("confirmation_state", event)
        self.assertNotIn("m5_structure_kind", event)
        self.assertIs(event["entry_authorized"], False)


if __name__ == "__main__":
    unittest.main()
