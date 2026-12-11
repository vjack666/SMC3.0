"""Checks that the loopback API works locally without prompting for a token."""
import http.client
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

import smc
from smc import Handler, LOCAL, LocalServer


class LocalHttpAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = LocalServer(("127.0.0.1", 0), Handler, market=None, notify=False)
        cls.host = str(cls.server.server_address[0])
        cls.port = int(cls.server.server_address[1])
        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True,
        )
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method, path, *, body=None, host=LOCAL,
                origin=f"http://{LOCAL}", content_type="application/json"):
        headers = {"Host": host}
        if origin is not None:
            headers["Origin"] = origin
        if body is not None:
            encoded = json.dumps(body).encode()
            headers["Content-Type"] = content_type
            headers["Content-Length"] = str(len(encoded))
        else:
            encoded = None
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.request(method, path, body=encoded, headers=headers)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def test_local_journal_and_notes_reads_need_no_token(self):
        journal = {"account": {"login": 1}}
        notes = {"ws": []}
        with patch.object(smc, "config", return_value={"server": "local"}), \
                patch.object(smc, "journal_path", return_value=object()), \
                patch.object(smc, "read_json", return_value=journal):
            status, _, body = self.request("GET", "/api/journal")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"journal": journal})

        with patch.object(smc, "read_json", return_value=notes):
            status, _, body = self.request("GET", "/api/notes")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), notes)

    def test_local_sync_and_notes_updates_need_no_token(self):
        journal = {"updated": True}
        with patch.object(smc, "config", return_value={"server": "local"}), \
                patch.object(smc, "sync", return_value=journal) as sync:
            status, _, body = self.request("POST", "/api/sync", body={})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"journal": journal})
        sync.assert_called_once()

        notes = {"ws": []}
        payload = {"symbol": "EURUSD", "tf": "M15", "action": "delete"}
        with patch.object(smc, "update_notes", return_value=notes) as update:
            status, _, body = self.request("POST", "/api/notes", body=payload)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), notes)
        update.assert_called_once_with(payload)

    def test_loopback_host_and_same_origin_checks_remain(self):
        with patch.object(smc, "config") as config:
            status, _, _ = self.request("GET", "/api/journal", host="attacker.invalid")
        self.assertEqual(status, 403)
        config.assert_not_called()

        with patch.object(smc, "sync") as sync:
            status, _, _ = self.request(
                "POST", "/api/sync", origin="http://attacker.invalid", body={})
        self.assertEqual(status, 403)
        sync.assert_not_called()

    def test_server_and_browser_have_no_local_token_gate(self):
        self.assertFalse(hasattr(self.server, "auth_token"))
        self.assertFalse(hasattr(smc, "load_local_token"))
        source = Path(__file__).with_name("app.js").read_text(encoding="utf-8")
        self.assertNotIn("localApiToken", source)
        self.assertNotIn("Authorization", source)
        self.assertNotIn("token local", source.lower())
        self.assertNotIn("http-token", source.lower())
        self.assertIn("fetch(path, options)", source)


if __name__ == "__main__":
    unittest.main()
