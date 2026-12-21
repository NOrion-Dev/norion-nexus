"""HTTP integration tests for tunnel security."""

import os
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from norion_nexus.server import create_app, create_server
from norion_nexus.security.token_verifier import LocalTokenVerifier


class TestTunnelHTTP(unittest.TestCase):

    def setUp(self):
        self.host = "norion-test.trycloudflare.com"

        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": self.host},
        ):
            self.verifier = LocalTokenVerifier()
            self.token = self.verifier.issue_token()
            server = create_server(self.verifier)
            app = create_app(server)

        self.client = self.enterContext(
            TestClient(
                app,
                base_url=f"https://{self.host}",
                follow_redirects=False,
            )
        )

        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.token}",
            "MCP-Protocol-Version": "2025-06-18",
        }

        self.payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "ping",
                "arguments": {},
            },
        }

    def test_authorized_tunnel(self):
        response = self.client.post(
            "/mcp",
            headers=self.headers,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()["result"]

        self.assertFalse(result.get("isError", False))
        self.assertEqual(
            result["structuredContent"]["result"],
            "NOrion Nexus is online.",
        )

    def test_missing_token(self):
        headers = self.headers.copy()
        del headers["Authorization"]

        response = self.client.post(
            "/mcp",
            headers=headers,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 401)

    def test_unauthorized_tunnel(self):
        headers = self.headers.copy()
        headers["Host"] = "another-test.trycloudflare.com"

        response = self.client.post(
            "/mcp",
            headers=headers,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 421)

    def test_unauthorized_origin(self):
        headers = self.headers.copy()
        headers["Origin"] = "https://example.invalid"

        response = self.client.post(
            "/mcp",
            headers=headers,
            json=self.payload,
        )

        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
