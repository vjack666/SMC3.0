"""Read-only server health and private managed-stop contract tests."""
import http.client
import io
import json
import threading
import unittest
from unittest.mock import patch

import smc
from diario import read_journal


class HealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = smc.LocalServer(("127.0.0.1", 0), smc.Handler,
                                     market=None, notify=False)
        cls.host, cls.port = cls.server.server_address
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def get(self, path, method="GET"):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.request(method, path, headers={"Host": smc.LOCAL, "Origin": f"http://{smc.LOCAL}"})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_health_reports_revision_mt5_catalog_and_safe_mode(self):
        mt5 = {"connected": True, "state": "CONNECTED",
               "checked_at_utc": "2026-12-01T17:00:00Z", "error_type": None}
        with patch.object(smc, "_source_revision", return_value="sha256:abc123"), \
             patch.object(smc, "_mt5_health", return_value=mt5):
            status, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "HEALTHY")
        self.assertEqual(payload["repository"], str(smc.ROOT.resolve()))
        self.assertEqual(payload["source_revision"], "sha256:abc123")
        self.assertEqual(payload["pid"], __import__("os").getpid())
        self.assertEqual(payload["catalog"]["state"], "CURRENT")
        self.assertEqual(payload["catalog"]["supported_count"], 33)
        self.assertTrue(payload["mt5_connected"])
        self.assertEqual(payload["mode"], "OBSERVE_ONLY_NO_ORDER")
        self.assertIs(payload["entry_authorized"], False)
        self.assertNotIn("login", payload)
        self.assertNotIn("server", payload)

    def test_health_is_degraded_when_mt5_is_unavailable(self):
        mt5 = {"connected": False, "state": "UNAVAILABLE",
               "checked_at_utc": "2026-12-01T17:00:00Z", "error_type": "MT5ConnectionError"}
        with patch.object(smc, "_source_revision", return_value="sha256:abc123"), \
             patch.object(smc, "_mt5_health", return_value=mt5):
            payload = smc.server_health()
        self.assertEqual(payload["status"], "DEGRADED")
        self.assertFalse(payload["mt5_connected"])
        self.assertFalse(payload["entry_authorized"])

    def test_health_endpoint_does_not_add_http_lifecycle_routes(self):
        for path in ("/api/lifecycle", "/api/shutdown", "/api/restart"):
            with self.subTest(path=path):
                status, _ = self.get(path)
                self.assertEqual(status, 404)

    def test_journal_routes_label_demo_and_do_not_serialize_login(self):
        account = dict(login=123456789, server="BrokerFixture", currency="USD",
                       trade_mode=0, balance=1000, equity=1000, profit=0, credit=0)
        fixture = {"account": account, "deals": []}
        settings = {"trade_mode": "DEMO"}
        with patch.object(smc, "_BOUND_SETTINGS", settings), \
             patch.object(smc, "read_journal", return_value=fixture) as read, \
             patch.object(smc, "sync", return_value=fixture) as sync:
            for method, path in (("GET", "/api/journal"), ("POST", "/api/sync")):
                with self.subTest(path=path):
                    status, payload = self.get(path, method)
                    self.assertEqual(status, 200)
                    self.assertEqual(payload["mt5_account_mode"], "DEMO")
                    self.assertEqual(payload["feed_scope"], "LOCAL_ACCOUNT_ONLY")
                    self.assertNotIn("login", payload["journal"]["account"])
                    self.assertEqual(payload["journal"]["account"]["balance"], 1000)
        read.assert_called_once_with(settings)
        sync.assert_called_once_with(settings)
        self.assertEqual(fixture["account"]["login"], 123456789)

    def test_scoped_journal_refuses_a_cached_ledger_from_a_different_demo(self):
        settings = {"state_scope": "account-v1", "trade_mode": "DEMO",
                    "login": 9001, "server": "BrokerFixture", "terminal": "terminal64.exe"}
        with patch("diario.read_json", return_value={"account": {
            "login": 9002, "server": "BrokerFixture", "trade_mode": 0,
        }}):
            with self.assertRaisesRegex(RuntimeError, "pertenece a otra cuenta"):
                read_journal(settings)

    def test_managed_stop_is_read_only_fixed_command_and_calls_shutdown(self):
        class FakeServer:
            def __init__(self):
                self.called = threading.Event()

            def shutdown(self):
                self.called.set()

        fake = FakeServer()
        with patch.object(smc.sys, "stdin", io.StringIO(
                '{"action":"RESTART"}\n{"action":"STOP"}\n')):
            smc._managed_shutdown_reader(fake)
        self.assertTrue(fake.called.wait(timeout=2))

    def test_supervisor_eof_performs_controlled_shutdown(self):
        class FakeServer:
            def __init__(self):
                self.called = threading.Event()

            def shutdown(self):
                self.called.set()

        fake = FakeServer()
        with patch.object(smc.sys, "stdin", io.StringIO("")):
            smc._managed_shutdown_reader(fake)
        self.assertTrue(fake.called.wait(timeout=2))


if __name__ == "__main__":
    unittest.main()
