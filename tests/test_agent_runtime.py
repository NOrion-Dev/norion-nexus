"""Exercise credential provisioning without opening a network port."""

import asyncio
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from norion_nexus import agent_runtime, codex, server
from norion_nexus.config import settings


class TestAgentRuntime(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {
            "XDG_RUNTIME_DIR": str(self.root), "NEXUS_TUNNEL_HOST": "",
        }))
        self.output = self.enterContext(redirect_stdout(StringIO()))
        self.run = self.enterContext(patch.object(agent_runtime.uvicorn, "run"))
        self.factory = self.enterContext(patch.object(
            server, "create_server", wraps=server.create_server
        ))

    def capture(self, app, **kwargs):
        self.assertEqual(kwargs["host"], "127.0.0.1")
        self.assertFalse(kwargs["proxy_headers"])
        self.assertFalse(kwargs["access_log"])
        self.auth = self.factory.call_args.args[0]
        first, = self.root.glob("norion-nexus-*.token")
        second, = self.root.glob("norion-reviewer-*/*.token")
        self.assertEqual(stat.S_IMODE(second.parent.stat().st_mode), 0o700)
        self.tokens = {}
        for agent, path in (("codex", first), ("reviewer", second)):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(path.stat().st_uid, os.getuid())
            token = path.read_text()
            self.tokens[agent] = token
            access = asyncio.run(self.auth.verify_token(token))
            self.assertEqual(access.client_id, agent)
        self.assertTrue(self.tokens["codex"] != self.tokens["reviewer"])

    def check_cleanup(self):
        self.assertFalse(list(self.root.iterdir()))
        for token in self.tokens.values():
            self.assertFalse(token in self.output.getvalue())
            self.assertIsNone(asyncio.run(self.auth.verify_token(token)))

    def test_lifecycle(self):
        self.run.side_effect = self.capture
        agent_runtime.main()
        self.check_cleanup()

    def test_launcher_selection(self):
        def start(app, **kwargs):
            self.capture(app, **kwargs)
            with patch.object(codex, "owns_listener", return_value=True):
                self.assertTrue(codex.read_token() == self.tokens["codex"])

        self.run.side_effect = start
        agent_runtime.main()
        self.check_cleanup()

    def test_http_with_both_files(self):
        def start(app, **kwargs):
            self.capture(app, **kwargs)
            url = f"http://{settings.host}:{settings.port}"
            with TestClient(app, base_url=url) as client:
                for token in self.tokens.values():
                    response = client.post(
                        settings.endpoint,
                        headers={
                            "Authorization": f"Bearer {token}",
                            "Accept": "application/json, text/event-stream",
                        },
                        json={"jsonrpc": "2.0", "method": "tools/list",
                              "id": 1, "params": {}},
                    )
                    self.assertEqual(response.status_code, 200)
                    tools = response.json()["result"]["tools"]
                    self.assertCountEqual(
                        [t["name"] for t in tools], ["ping", "get_server_info"]
                    )

        self.run.side_effect = start
        agent_runtime.main()
        self.check_cleanup()

    def test_server_failure(self):
        def fail(app, **kwargs):
            self.capture(app, **kwargs)
            raise OSError("Simulated startup failure")

        self.run.side_effect = fail
        with self.assertRaises(OSError):
            agent_runtime.main()
        self.check_cleanup()

    def test_partial_provisioning_failure(self):
        provision = agent_runtime._provision

        def fail(stack, auth, agent, directory, prefix):
            if agent == "reviewer":
                raise OSError("Simulated second file failure")
            path = provision(stack, auth, agent, directory, prefix)
            self.auth = auth
            self.tokens = {agent: path.read_text()}
            return path

        with patch.object(agent_runtime, "_provision", side_effect=fail):
            with self.assertRaises(OSError):
                agent_runtime.main()
        self.run.assert_not_called()
        self.check_cleanup()

    def test_existing_file_preserved(self):
        path = self.root / "norion-nexus-local-123-test.token"
        path.write_text("synthetic")
        with self.assertRaises(RuntimeError):
            agent_runtime.main()
        self.run.assert_not_called()
        self.assertEqual(path.read_text(), "synthetic")

    def test_tunnel_rejected(self):
        with patch.dict(os.environ, {"NEXUS_TUNNEL_HOST": "test.trycloudflare.com"}):
            with self.assertRaises(RuntimeError):
                agent_runtime.main()
        self.run.assert_not_called()
        self.assertFalse(list(self.root.iterdir()))
