"""HTTP integration security tests for NOrion Nexus."""

import time
import unittest
from unittest.mock import AsyncMock, patch

from starlette.testclient import TestClient
from mcp.server.auth.provider import AccessToken

from norion_nexus.config import settings
from norion_nexus.server import create_app, create_server
from norion_nexus.security.token_verifier import LocalTokenVerifier


class TestHTTPSecurity(unittest.TestCase):

    def setUp(self):
        self.verifier = LocalTokenVerifier()
        self.server = create_server(self.verifier)
        self.app = create_app(self.server)

        self.client = self.enterContext(
            TestClient(
                self.app,
                base_url="http://127.0.0.1:8000",
                follow_redirects=False,
            )
        )

        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-06-18",
        }

        self.payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {
                    "name": "NOrion Security Test",
                    "version": "0.1.0",
                },
            },
        }

    def send_request(self, token=None, extra_headers=None, payload=None):
        headers = self.headers.copy()

        if token is not None:
            headers["Authorization"] = f"Bearer {token}"

        if extra_headers:
            headers.update(extra_headers)

        return self.client.post(
            settings.endpoint,
            headers=headers,
            json=payload if payload is not None else self.payload,
        )

    def test_missing_token(self):
        response = self.send_request()

        self.assertEqual(response.status_code, 401)
        self.assertIn("www-authenticate", response.headers)

    def test_invalid_token(self):
        self.verifier.issue_token()
        response = self.send_request("invalid-token")

        self.assertEqual(response.status_code, 401)

    def test_expired_token(self):
        with patch(
            "norion_nexus.security.token_verifier.time.time",
            return_value=time.time() - 3600,
        ):
            token = self.verifier.issue_token()

        response = self.send_request(token)

        self.assertEqual(response.status_code, 401)

    def test_revoked_token(self):
        token = self.verifier.issue_token()
        self.verifier.revoke_token()

        response = self.send_request(token)

        self.assertEqual(response.status_code, 401)

    def test_insufficient_permissions(self):
        token = self.verifier.issue_token()

        restricted_access = AccessToken(
            token=token,
            client_id="restricted-test-client",
            scopes=[],
            expires_at=int(time.time()) + 900,
            resource=settings.resource_url,
        )

        with patch.object(
            self.verifier,
            "verify_token",
            new=AsyncMock(return_value=restricted_access),
        ):
            response = self.send_request(token)

        self.assertEqual(response.status_code, 403)

    def test_wrong_resource(self):
        token = self.verifier.issue_token()

        wrong_resource = AccessToken(
            token=token,
            client_id="resource-test-client",
            scopes=["nexus:read"],
            expires_at=int(time.time()) + 900,
            resource="https://example.invalid/mcp",
        )

        with patch.object(
            self.verifier,
            "verify_token",
            new=AsyncMock(return_value=wrong_resource),
        ):
            response = self.send_request(token)

        self.assertEqual(response.status_code, 401)

    def test_unauthorized_host(self):
        token = self.verifier.issue_token()

        response = self.send_request(
            token,
            extra_headers={"Host": "example.invalid"},
        )

        self.assertIn(response.status_code, (400, 403, 421))

    def test_unauthorized_origin(self):
        token = self.verifier.issue_token()

        response = self.send_request(
            token,
            extra_headers={"Origin": "https://example.invalid"},
        )

        self.assertIn(response.status_code, (400, 403, 421))

    def test_authorized_initialization(self):
        token = self.verifier.issue_token()

        response = self.send_request(token)

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn("result", data)
        self.assertNotIn("error", data)
        self.assertEqual(
            data["result"]["serverInfo"]["name"],
            settings.app_name,
        )

    def test_authorized_ping(self):
        token = self.verifier.issue_token()

        payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "ping",
                "arguments": {},
            },
        }

        response = self.send_request(token, payload=payload)

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertNotIn("error", data)
        self.assertFalse(data["result"].get("isError", False))
        self.assertEqual(
            data["result"]["content"][0]["text"],
            "NOrion Nexus is online.",
        )


if __name__ == "__main__":
    unittest.main()
