"""Security tests for resource-bound token verification."""

import unittest
from unittest.mock import AsyncMock

from mcp.server.auth.provider import AccessToken

from norion_nexus.security.resource_verifier import ResourceBoundVerifier


LOCAL = "http://127.0.0.1:8000/mcp"
REMOTE = "https://norion-test.trycloudflare.com/mcp"
OTHER = "https://another-test.trycloudflare.com/mcp"


class TestResourceBoundVerifier(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.backend = AsyncMock()

    def make_token(self, resource):
        return AccessToken(
            token="unit-test-only",
            client_id="test-client",
            scopes=["nexus:read"],
            resource=resource,
        )

    async def test_valid_local_token(self):
        token = self.make_token(LOCAL)
        self.backend.verify_token.return_value = token

        verifier = ResourceBoundVerifier(self.backend, LOCAL)
        result = await verifier.verify_token("unit-test-only")

        self.assertIs(result, token)
        self.backend.verify_token.assert_awaited_once_with(
            "unit-test-only"
        )

    async def test_valid_remote_token(self):
        token = self.make_token(REMOTE)
        self.backend.verify_token.return_value = token

        verifier = ResourceBoundVerifier(self.backend, REMOTE)
        result = await verifier.verify_token("unit-test-only")

        self.assertIs(result, token)

    async def test_local_token_on_remote(self):
        self.backend.verify_token.return_value = self.make_token(LOCAL)

        verifier = ResourceBoundVerifier(self.backend, REMOTE)
        result = await verifier.verify_token("unit-test-only")

        self.assertIsNone(result)

    async def test_remote_token_on_local(self):
        self.backend.verify_token.return_value = self.make_token(REMOTE)

        verifier = ResourceBoundVerifier(self.backend, LOCAL)
        result = await verifier.verify_token("unit-test-only")

        self.assertIsNone(result)

    async def test_different_tunnel(self):
        self.backend.verify_token.return_value = self.make_token(OTHER)

        verifier = ResourceBoundVerifier(self.backend, REMOTE)
        result = await verifier.verify_token("unit-test-only")

        self.assertIsNone(result)

    async def test_missing_resource(self):
        self.backend.verify_token.return_value = self.make_token(None)

        verifier = ResourceBoundVerifier(self.backend, LOCAL)
        result = await verifier.verify_token("unit-test-only")

        self.assertIsNone(result)

    async def test_invalid_token(self):
        self.backend.verify_token.return_value = None

        verifier = ResourceBoundVerifier(self.backend, LOCAL)
        result = await verifier.verify_token("invalid")

        self.assertIsNone(result)

    def test_empty_resource(self):
        for resource in ("", " ", "   "):
            with self.subTest(resource=resource):
                with self.assertRaises(ValueError):
                    ResourceBoundVerifier(self.backend, resource)


if __name__ == "__main__":
    unittest.main()
