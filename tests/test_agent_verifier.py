"""Independent credentials and server-side project permission decisions."""

import unittest
from unittest.mock import patch

from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.security.project_access import Grant, Operation, ProjectPolicy
from norion_nexus.security.resource import get_resource_url
from norion_nexus.security.token_verifier import LocalTokenVerifier


class TestAgentVerifier(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.url = get_resource_url()
        self.auth = AgentVerifier(("alpha", "beta"), self.url)
        self.addCleanup(self.auth.revoke_all)
        self.a = self.auth.issue_token("alpha")
        self.b = self.auth.issue_token("beta")
        self.policy = ProjectPolicy((Grant("alpha", "one", Operation.READ),))

    async def test_independent_identities(self):
        for token, agent in ((self.a, "alpha"), (self.b, "beta")):
            access = await self.auth.verify_token(token)
            self.assertEqual(access.client_id, agent)
            self.assertEqual(access.resource, self.url)

    async def test_rotation(self):
        new = self.auth.issue_token("alpha")
        self.assertIsNone(await self.auth.verify_token(self.a))
        self.assertIsNotNone(await self.auth.verify_token(new))
        self.assertIsNotNone(await self.auth.verify_token(self.b))

    async def test_revocation(self):
        self.auth.revoke_token("alpha")
        with self.assertRaises(PermissionError):
            await self.auth.authorize(self.a, self.policy, "one", Operation.READ)
        self.assertIsNotNone(await self.auth.verify_token(self.b))

    async def test_shutdown(self):
        self.auth.revoke_all()
        for token in (self.a, self.b):
            self.assertIsNone(await self.auth.verify_token(token))

    async def test_expiration(self):
        access = await self.auth.verify_token(self.a)
        with patch("norion_nexus.security.token_verifier.time") as clock:
            clock.time.return_value = access.expires_at
            self.assertIsNone(await self.auth.verify_token(self.a))

    async def test_wrong_resource(self):
        other = AgentVerifier(("alpha",), "https://other.invalid/mcp")
        self.addCleanup(other.revoke_all)
        self.assertIsNone(await other.verify_token(other.issue_token("alpha")))

    async def test_untrusted_credentials(self):
        legacy = LocalTokenVerifier()
        self.addCleanup(legacy.revoke_token)
        for token in ("", "alpha", "invalid", legacy.issue_token()):
            with self.assertRaises(PermissionError):
                await self.auth.authorize(token, self.policy, "one", Operation.READ)

    async def test_project_decisions(self):
        result = await self.auth.authorize(self.a, self.policy, "one", Operation.READ)
        self.assertEqual(result, "alpha")
        for token, project, op in (
            (self.b, "one", Operation.READ),
            (self.a, "two", Operation.READ),
            (self.a, "one", Operation.APPEND),
        ):
            with self.assertRaises(PermissionError):
                await self.auth.authorize(token, self.policy, project, op)

    def test_registry(self):
        for agents in ((), ("",), ("alpha", "alpha"), ("norion-local-client",)):
            with self.assertRaises(ValueError):
                AgentVerifier(agents, self.url)
        with self.assertRaises(KeyError):
            self.auth.issue_token("unregistered")
