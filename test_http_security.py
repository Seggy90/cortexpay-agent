import http.client
import json
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

from app import Handler


class HttpSecurityTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 5)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, **overrides):
        headers = {"Host": "127.0.0.1:8794",
                   "Origin": "http://127.0.0.1:8794",
                   "Content-Type": "application/json"}
        headers.update(overrides)
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def test_host_rejected(self):
        self.assertEqual(self.request("GET", "/", Host="evil.example")[0], 403)

    def test_origin_rejected(self):
        with patch("app.approve") as approve:
            self.assertEqual(self.request("POST", "/approve", '{"session":"x"}',
                                          Origin="https://evil.example")[0], 403)
            approve.assert_not_called()

    def test_invalid_payloads(self):
        with patch("app.analyze") as analyze:
            for body in ("[]", "{}", "{", "x" * 501):
                with self.subTest(body=body[:20]):
                    self.assertEqual(self.request("POST", "/run", body)[0], 400)
            analyze.assert_not_called()

    def test_valid_dispatch_mocked(self):
        data = {"recipient": "test", "amount": 1, "limit": 2, "live": False}
        with patch("app.analyze", return_value={"ok": True}) as analyze:
            status, headers, body = self.request("POST", "/run", json.dumps(data))
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), {"ok": True})
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertEqual(headers["X-Frame-Options"], "DENY")
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
            analyze.assert_called_once_with(**data)

    def test_page_script_policy(self):
        policies = set()
        for _ in range(2):
            status, headers, body = self.request("GET", "/")
            self.assertEqual(status, 200)
            self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
            self.assertEqual(headers["Referrer-Policy"], "no-referrer")
            script = headers["Content-Security-Policy"].split("script-src ")[1].split(";")[0]
            self.assertRegex(script, r"^'nonce-[A-Za-z0-9_-]+'$")
            self.assertIn(('<script nonce="' + script[7:-1] + '">').encode(), body)
            policies.add(script)
        self.assertEqual(len(policies), 2)

    def test_unique_request_fields(self):
        with patch("app.approve") as approve:
            status, _, _ = self.request("POST", "/approve", '{"session":"one","session":"two"}')
            self.assertEqual(status, 400)
            approve.assert_not_called()

    def test_private_errors_and_lock_recovery(self):
        body = json.dumps(dict(recipient="Nova", amount=50, limit=100, live=False))
        with patch("app.analyze", side_effect=[ValueError("private diagnostic"),
                                              RuntimeError("private diagnostic"), {"ok": True}]):
            for expected in (400, 503, 200):
                status, _, response = self.request("POST", "/run", body)
                self.assertEqual(status, expected)
                self.assertNotIn(b"private diagnostic", response)
                self.assertNotIn(b"RuntimeError", response)

    def test_busy_model_does_not_dispatch(self):
        from app import model_lock
        with model_lock, patch("app.analyze") as analyze:
            body = json.dumps(dict(recipient="Atlas", amount=1, limit=100, live=False))
            self.assertEqual(self.request("POST", "/run", body)[0], 503)
            analyze.assert_not_called()
