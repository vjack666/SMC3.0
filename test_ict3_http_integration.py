"""HTTP tests for the supported ICT3 timeframe profile."""
import http.client
import json
import threading
import unittest
from unittest.mock import patch

import ict
import smc
from smc import LOCAL, Handler, LocalServer

PROFILE = ("D1", "H4", "H1", "M15")
CUTOFF = 1_700_000_000


def payload(symbol="EURUSD"):
    return {
        "enabled": True, "symbol": symbol, "frame": "M15",
        "ict3": {
            "schema_version": "0.3-m15", "mode": "OBSERVE_ONLY_NO_ORDER",
            "authority_timeframes": list(PROFILE), "events": [],
            "load": {"frames": list(PROFILE),
                     "load_reason": "SUPPORTED_PROFILE_LOADED"},
        },
    }


class Ict3HttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings_patch = patch.object(smc, "runtime_config", return_value={})
        cls.settings_patch.start()
        cls.server = LocalServer(("127.0.0.1", 0), Handler, market=None, notify=False)
        cls.host, cls.port = cls.server.server_address
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      kwargs={"poll_interval": 0.01}, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.settings_patch.stop()

    def get(self, path):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.request("GET", path, headers={"Host": LOCAL})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_supported_profile_reads_only_d1_h4_h1_m15(self):
        reads = []

        def fake_read(settings, symbol, frames):
            reads.append(tuple(frames))
            return 2, 0.01, {frame: () for frame in frames}, ()

        with patch.object(ict, "read_bars", side_effect=fake_read), \
             patch.object(ict, "analyze_bars", return_value=payload()):
            status, body = self.get(f"/api/ict?symbol=EURUSD&tf=M15&at={CUTOFF}")
        self.assertEqual(status, 200)
        self.assertEqual(reads, [PROFILE])
        self.assertEqual(body["ict3"]["load"]["frames"], list(PROFILE))

    def test_unsupported_minute_frames_are_rejected_before_any_read(self):
        for frame in ("M1", "M5"):
            with self.subTest(frame=frame), \
                 patch.object(ict, "read_bars") as read_bars:
                status, body = self.get(
                    f"/api/ict?symbol=EURUSD&tf={frame}&at={CUTOFF}")
                self.assertEqual(status, 400)
                self.assertIn("Marco temporal no soportado", body["error"])
                read_bars.assert_not_called()


if __name__ == "__main__":
    unittest.main()
