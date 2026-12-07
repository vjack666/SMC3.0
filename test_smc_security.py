"""Focused authorization tests for the local SMC HTTP server."""
import http.client
import json
from pathlib import Path
import secrets
import threading
import unittest
from unittest.mock import patch

import smc
from smc import Handler, LOCAL, LocalServer


class LocalHttpSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.token = secrets.token_urlsafe(32)
        cls.server = LocalServer(
            ("127.0.0.1", 0), Handler, market=None, notify=False,
            auth_token=cls.token,
        )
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

    def request(self, method, path, *, token=None, body=None, host=LOCAL,
                origin=f"http://{LOCAL}", content_type="application/json"):
        headers = {"Host": host}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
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

    def test_sensitive_gets_reject_missing_and_wrong_tokens_before_io(self):
        for path, operation in (("/api/journal", "config"),
                                ("/api/notes", "read_json")):
            for token in (None, secrets.token_urlsafe(32), "malformed"):
                with self.subTest(path=path, token=token), \
                     patch.object(smc, operation) as mocked:
                    status, headers, body = self.request("GET", path, token=token)
                    self.assertEqual(status, 401)
                    self.assertEqual(headers["WWW-Authenticate"], "Bearer")
                    self.assertIn("error", json.loads(body))
                    mocked.assert_not_called()

    def test_sensitive_posts_reject_missing_and_wrong_tokens_before_io(self):
        requests = (
            ("/api/sync", "config", None),
            ("/api/notes", "update_notes", {"action": "delete"}),
        )
        for path, operation, payload in requests:
            for token in (None, secrets.token_urlsafe(32), "malformed"):
                with self.subTest(path=path, token=token), \
                     patch.object(smc, operation) as mocked:
                    status, _, _ = self.request(
                        "POST", path, token=token, body=payload)
                    self.assertEqual(status, 401)
                    mocked.assert_not_called()

    def test_valid_tokens_allow_sensitive_reads_and_posts(self):
        journal = {"account": {"login": 1}}
        notes = {"ws": []}
        with patch.object(smc, "config", return_value={"server": "x"}), \
             patch.object(smc, "journal_path", return_value=object()), \
             patch.object(smc, "read_json", return_value=journal):
            status, _, body = self.request(
                "GET", "/api/journal", token=self.token)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), {"journal": journal})
        with patch.object(smc, "read_json", return_value=notes):
            status, _, body = self.request("GET", "/api/notes", token=self.token)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), notes)
        with patch.object(smc, "config", return_value={"server": "x"}), \
             patch.object(smc, "sync", return_value=journal) as sync:
            status, _, body = self.request(
                "POST", "/api/sync", token=self.token, body={})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), {"journal": journal})
            sync.assert_called_once()
        payload = {"symbol": "EURUSD", "tf": "M15", "action": "delete"}
        with patch.object(smc, "update_notes", return_value=notes) as update:
            status, _, body = self.request(
                "POST", "/api/notes", token=self.token, body=payload)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), notes)
            update.assert_called_once_with(payload)

    def test_host_and_origin_cannot_substitute_for_or_bypass_token(self):
        with patch.object(smc, "config") as config:
            status, _, _ = self.request(
                "GET", "/api/journal", host=f"http://{LOCAL}", token=None,
                origin=f"http://{LOCAL}")
            self.assertEqual(status, 403)
            config.assert_not_called()
        with patch.object(smc, "sync") as sync:
            status, _, _ = self.request(
                "POST", "/api/sync", token=None, origin=f"http://{LOCAL}", body={})
            self.assertEqual(status, 401)
            sync.assert_not_called()
            status, _, _ = self.request(
                "POST", "/api/sync", token=self.token,
                origin="http://attacker.invalid", body={})
            self.assertEqual(status, 403)
            sync.assert_not_called()

    def test_server_without_token_fails_closed(self):
        prior = self.server.auth_token
        self.server.auth_token = None
        try:
            with patch.object(smc, "config") as config:
                status, _, _ = self.request("GET", "/api/journal")
                self.assertEqual(status, 401)
                config.assert_not_called()
        finally:
            self.server.auth_token = prior

    def test_token_file_failure_closes_server_startup(self):
        path = Path(__file__).with_name("security-token-unit-test")
        path.unlink(missing_ok=True)
        try:
            with patch.object(
                    smc, "_protect_token_file",
                    side_effect=PermissionError("ACL insegura")):
                with self.assertRaisesRegex(PermissionError, "ACL insegura"):
                    smc.load_local_token(path)
            self.assertFalse(path.read_text(encoding="ascii"))
        finally:
            path.unlink(missing_ok=True)

    def test_browser_only_attaches_token_to_sensitive_paths(self):
        source = Path(__file__).with_name("app.js").read_text(encoding="utf-8")
        self.assertIn("window.location.hash.slice(1)", source)
        self.assertIn("window.history.replaceState", source)
        self.assertIn("headers.set('Authorization', 'Bearer ' + localApiToken)", source)
        self.assertIn("if (sensitiveApiPaths.has(pathname))", source)


if __name__ == "__main__":
    unittest.main()
