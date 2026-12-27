"""Policy tests using synthetic identities only."""

import unittest

from norion_nexus.security.project_access import Grant, Operation, ProjectPolicy


class TestProjectAccess(unittest.TestCase):
    def setUp(self):
        self.policy = ProjectPolicy((
            Grant("alpha", "one", Operation.READ),
            Grant("beta", "one", Operation.APPEND),
        ))

    def check(self, agent, project, operation):
        self.policy.require(
            verified_agent_id=agent, project_id=project, operation=operation
        )

    def test_explicit_grants(self):
        self.check("alpha", "one", Operation.READ)
        self.check("beta", "one", Operation.APPEND)

    def test_empty_policy(self):
        self.policy = ProjectPolicy()
        with self.assertRaises(PermissionError):
            self.check("alpha", "one", Operation.READ)

    def test_project_isolation(self):
        with self.assertRaises(PermissionError):
            self.check("alpha", "two", Operation.READ)

    def test_read_only(self):
        with self.assertRaises(PermissionError):
            self.check("alpha", "one", Operation.APPEND)

    def test_append_only(self):
        with self.assertRaises(PermissionError):
            self.check("beta", "one", Operation.READ)

    def test_unrecognized_agent(self):
        for agent in (None, "", " ", "alpha ", "gamma", "norion-local-client"):
            with self.subTest(agent=agent), self.assertRaises(PermissionError):
                self.check(agent, "one", Operation.READ)

    def test_invalid_operation(self):
        for op in ("nexus:read", "memory:read", "delete", None):
            with self.subTest(op=op), self.assertRaises(PermissionError):
                self.check("alpha", "one", op)

    def test_invalid_grants(self):
        for grant in (
            Grant("norion-local-client", "one", Operation.READ),
            Grant("", "one", Operation.READ),
            Grant("alpha", " ", Operation.READ),
            Grant("alpha", "one", "nexus:read"),
        ):
            with self.subTest(grant=grant), self.assertRaises(ValueError):
                ProjectPolicy((grant,))
