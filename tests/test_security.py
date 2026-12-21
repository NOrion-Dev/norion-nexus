"""Security tests for NOrion Nexus."""

import unittest
from unittest.mock import patch

from norion_nexus.config import settings
from norion_nexus.security.token_verifier import LocalTokenVerifier


class TestLocalTokenVerifier(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.verifier = LocalTokenVerifier()

    async def test_valid_token(self):
        token = self.verifier.issue_token()
        result = await self.verifier.verify_token(token)

        self.assertIsNotNone(result)
        self.assertEqual(result.client_id, "norion-local-client")

    async def test_invalid_token(self):
        self.verifier.issue_token()
        result = await self.verifier.verify_token("invalid-token")

        self.assertIsNone(result)

    async def test_empty_token(self):
        self.verifier.issue_token()
        result = await self.verifier.verify_token("")

        self.assertIsNone(result)

    async def test_missing_issued_token(self):
        result = await self.verifier.verify_token("unknown")

        self.assertIsNone(result)

    async def test_expired_token(self):
        with patch(
            "norion_nexus.security.token_verifier.time.time",
            return_value=1000,
        ):
            token = self.verifier.issue_token()

        with patch(
            "norion_nexus.security.token_verifier.time.time",
            return_value=1000 + settings.token_lifetime_seconds,
        ):
            result = await self.verifier.verify_token(token)

        self.assertIsNone(result)

    async def test_revoked_token(self):
        token = self.verifier.issue_token()
        self.verifier.revoke_token()

        result = await self.verifier.verify_token(token)

        self.assertIsNone(result)

    async def test_token_rotation(self):
        old_token = self.verifier.issue_token()
        new_token = self.verifier.issue_token()

        self.assertIsNone(
            await self.verifier.verify_token(old_token)
        )
        self.assertIsNotNone(
            await self.verifier.verify_token(new_token)
        )

    async def test_token_permissions(self):
        token = self.verifier.issue_token()
        result = await self.verifier.verify_token(token)

        self.assertIsNotNone(result)
        self.assertEqual(result.scopes, ["nexus:read"])
        self.assertEqual(result.resource, settings.resource_url)


if __name__ == "__main__":
    unittest.main()
