"""HTTP contract for the read-only /api/watchlist route (ephemeral port)."""
import http.client
import threading
import unittest

from smc import LOCAL, Handler, LocalServer


class _Market:
    def __init__(self):
        self.calls = 0

    def watchlist(self):
        self.calls += 1
        return {"schema_version": "ict3.watchlist/1.0",
                "mode": "OBSERVE_ONLY_NO_ORDER", "entry_authorized": False,
                "scenarios": [], "empty_reason": "no_qualifying_scenarios"}


class WatchlistHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.market = _Market()
        cls.server = LocalServer(("127.0.0.1", 0), Handler,
                                 market=cls.market, notify=False)
        cls.host, cls.port = cls.server.server_address[0], cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      kwargs={"poll_interval": 0.01}, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def get(self, path, host=LOCAL):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.request("GET", path, headers={"Host": host})
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def test_watchlist_route_is_read_only_and_hardened(self):
        status, headers, body = self.get("/api/watchlist")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        import json
        payload = json.loads(body.decode("utf-8"))
        self.assertEqual(payload["mode"], "OBSERVE_ONLY_NO_ORDER")
        self.assertFalse(payload["entry_authorized"])
        self.assertEqual(payload["scenarios"], [])

    def test_watchlist_route_rejects_bad_host(self):
        status, _, _ = self.get("/api/watchlist", host="malicious.example")
        self.assertEqual(status, 403)

    def test_watchlist_route_does_not_recompute(self):
        before = self.market.calls
        self.get("/api/watchlist")
        self.get("/api/watchlist")
        self.assertEqual(self.market.calls, before + 2)


if __name__ == "__main__":
    unittest.main()
