"""Resource isolation integration tests."""

import asyncio
import os
import unittest

from unittest.mock import patch
from starlette.testclient import TestClient

from norion_nexus.server import create_app, create_server
from norion_nexus.security.token_verifier import LocalTokenVerifier


class TestResourceIsolation(unittest.TestCase):

    LOCAL = ""
    REMOTE_A = "norion-a.trycloudflare.com"
    REMOTE_B = "norion-b.trycloudflare.com"

    def issue_token(self, host):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": host},
        ):
            verifier = LocalTokenVerifier()
            token = verifier.issue_token()

        return verifier, token

    def request(self, verifier, token, host):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": host},
        ):
            server = create_server(verifier)
            app = create_app(server)

        base_url = (
            f"https://{host}"
            if host
            else "http://127.0.0.1:8000"
        )

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-06-18",
        }

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "ping",
                "arguments": {},
            },
        }

        with TestClient(
            app,
            base_url=base_url,
            follow_redirects=False,
        ) as client:
            return client.post(
                "/mcp",
                headers=headers,
                json=payload,
            )

    def test_local_token_local_server(self):
        verifier, token = self.issue_token(self.LOCAL)

        response = self.request(
            verifier, token, self.LOCAL
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["result"]["structuredContent"]["result"],
            "NOrion Nexus is online.",
        )

    def test_remote_token_matching_server(self):
        verifier, token = self.issue_token(self.REMOTE_A)

        response = self.request(
            verifier, token, self.REMOTE_A
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["result"]["structuredContent"]["result"],
            "NOrion Nexus is online.",
        )

    def test_local_token_remote_server(self):
        verifier, token = self.issue_token(self.LOCAL)

        response = self.request(
            verifier, token, self.REMOTE_A
        )

        self.assertEqual(response.status_code, 401)

    def test_remote_token_local_server(self):
        verifier, token = self.issue_token(self.REMOTE_A)

        response = self.request(
            verifier, token, self.LOCAL
        )

        self.assertEqual(response.status_code, 401)

    def test_remote_token_different_domain(self):
        verifier, token = self.issue_token(self.REMOTE_A)

        response = self.request(
            verifier, token, self.REMOTE_B
        )

        self.assertEqual(response.status_code, 401)

    def test_resource_identity_is_preserved(self):
        verifier, token = self.issue_token(self.REMOTE_A)

        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": self.REMOTE_B},
        ):
            access = asyncio.run(
                verifier.verify_token(token)
            )

        self.assertIsNotNone(access)

        self.assertEqual(
            access.resource,
            f"https://{self.REMOTE_A}/mcp",
        )


if __name__ == "__main__":
    unittest.main()
