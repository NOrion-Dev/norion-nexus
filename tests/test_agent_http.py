"""Exercise agent verification using the in-process MCP HTTP transport."""

import os
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from norion_nexus.config import settings
from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.server import create_app, create_server


class TestAgentHTTP(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"NEXUS_TUNNEL_HOST": ""}))
        self.auth = AgentVerifier(("alpha", "beta"), settings.resource_url)
        self.addCleanup(self.auth.revoke_all)
        self.alpha = self.auth.issue_token("alpha")
        self.beta = self.auth.issue_token("beta")
        self.client = self.enterContext(TestClient(
            create_app(create_server(self.auth)),
            base_url=f"http://{settings.host}:{settings.port}",
        ))

    def request(self, token, tool=None):
        headers = {"Accept": "application/json, text/event-stream"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        return self.client.post(
            settings.endpoint,
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call" if tool else "tools/list",
                "params": {"name": tool, "arguments": {}} if tool else {},
            },
        )

    def check_tools(self, token):
        response = self.request(token)
        self.assertEqual(response.status_code, 200)
        tools = response.json()["result"]["tools"]
        self.assertCountEqual(
            [tool["name"] for tool in tools], ["ping", "get_server_info"]
        )

    def test_discovery_for_both_agents(self):
        self.check_tools(self.alpha)
        self.check_tools(self.beta)

    def test_missing_or_invalid(self):
        for token in (None, "invalid", "alpha"):
            self.assertEqual(self.request(token).status_code, 401)

    def test_revoke_one_agent(self):
        self.check_tools(self.alpha)
        self.auth.revoke_token("alpha")
        self.assertEqual(self.request(self.alpha, "ping").status_code, 401)
        response = self.request(self.beta, "ping")
        self.assertEqual(response.status_code, 200)
        result = response.json()["result"]
        self.assertFalse(result.get("isError", False))
        self.assertEqual(result["content"][0]["text"], "NOrion Nexus is online.")

    def test_rotation(self):
        replacement = self.auth.issue_token("alpha")
        self.assertEqual(self.request(self.alpha).status_code, 401)
        self.check_tools(replacement)
        self.check_tools(self.beta)

    def test_revoke_all(self):
        self.auth.revoke_all()
        for token in (self.alpha, self.beta):
            self.assertEqual(self.request(token).status_code, 401)
