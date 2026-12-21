"""Bearer authentication regression tests."""

import os
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from norion_nexus.server import create_app, create_server
from norion_nexus.security.token_verifier import LocalTokenVerifier


LOCAL = "http://127.0.0.1:8000"
TUNNEL = "norion-test.trycloudflare.com"
REMOTE = f"https://{TUNNEL}"


class TestBearerAuthentication(unittest.TestCase):

    def build_app(self, host):
        with patch.dict(os.environ, {"NEXUS_TUNNEL_HOST": host}):
            verifier = LocalTokenVerifier()
            server = create_server(verifier)
            return create_app(server)

    def check_challenge(self, host, base_url):
        app = self.build_app(host)

        with TestClient(app, base_url=base_url) as client:
            response = client.post(
                "/mcp",
                headers={
                    "Accept": "application/json, text/event-stream",
                    "Content-Type": "application/json",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/list",
                    "params": {},
                },
            )

            self.assertEqual(response.status_code, 401)

            challenge = response.headers.get(
                "www-authenticate", ""
            ).lower()

            self.assertTrue(challenge.startswith("bearer"))
            self.assertNotIn("resource_metadata", challenge)
            self.assertNotIn("127.0.0.1", challenge)
            self.assertNotIn("localhost", challenge)

    def check_metadata(self, host, base_url, endpoint):
        app = self.build_app(host)

        with TestClient(app, base_url=base_url) as client:
            response = client.get(
                endpoint,
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 404)

    def test_local_bearer_challenge(self):
        self.check_challenge("", LOCAL)

    def test_remote_bearer_challenge(self):
        self.check_challenge(TUNNEL, REMOTE)

    def test_local_resource_metadata_disabled(self):
        self.check_metadata(
            "",
            LOCAL,
            "/.well-known/oauth-protected-resource/mcp",
        )

    def test_remote_resource_metadata_disabled(self):
        self.check_metadata(
            TUNNEL,
            REMOTE,
            "/.well-known/oauth-protected-resource/mcp",
        )

    def test_local_authorization_metadata_disabled(self):
        self.check_metadata(
            "",
            LOCAL,
            "/.well-known/oauth-authorization-server",
        )

    def test_remote_authorization_metadata_disabled(self):
        self.check_metadata(
            TUNNEL,
            REMOTE,
            "/.well-known/oauth-authorization-server",
        )


if __name__ == "__main__":
    unittest.main()
