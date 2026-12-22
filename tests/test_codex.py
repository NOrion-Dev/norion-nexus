"""Local Codex launcher security and integration tests."""

import os
import socket
import tempfile
import time
import unittest

from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from norion_nexus import codex


class TestCodex(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        self.root = Path(tmp.name)

        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "XDG_RUNTIME_DIR": tmp.name,
                    "NEXUS_TUNNEL_HOST": "",
                },
            )
        )

        os.environ.pop("NEXUS_MCP_TOKEN", None)

        self.listener = socket.socket()
        self.addCleanup(self.listener.close)

        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()

        port = self.listener.getsockname()[1]

        self.enterContext(
            patch.object(
                codex,
                "settings",
                replace(codex.settings, port=port),
            )
        )

        self.path = self.root / (
            f"norion-nexus-local-{os.getpid()}-mock.token"
        )

        self.token = "X" * 43
        self.path.write_text(self.token)
        self.path.chmod(0o600)

    def test_launch(self):
        with patch(
            "shutil.which",
            return_value="/test/codex",
        ), patch("os.execve") as run:
            codex.main()

        run.assert_called_once()

        _, args, env = run.call_args.args

        self.assertEqual(
            env["NEXUS_MCP_TOKEN"],
            self.token,
        )

        self.assertNotIn("NEXUS_MCP_TOKEN", os.environ)
        self.assertNotIn(self.token, str(args))

        self.assertIn(
            f'mcp_servers.norion_nexus.url="{codex.settings.resource_url}"',
            args,
        )

        self.assertIn(
            'mcp_servers.norion_nexus.enabled_tools=["ping","get_server_info"]',
            args,
        )

        # Check the launch contract separately from live shell behavior.
        options = [args[i + 1] for i, arg in enumerate(args) if arg == "-c"]
        disabled = [args[i + 1] for i, arg in enumerate(args) if arg == "--disable"]
        self.assertIn("shell_snapshot", disabled)
        self.assertIn(
            'mcp_servers.norion_nexus.bearer_token_env_var="NEXUS_MCP_TOKEN"',
            options,
        )
        self.assertEqual(
            [item for item in options if item.startswith("shell_environment_policy.")],
            ["shell_environment_policy.ignore_default_excludes=false"],
        )

    def test_no_server(self):
        self.listener.close()

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_wrong_process(self):
        self.path.rename(
            self.root / "norion-nexus-local-99999999-test.token"
        )

        with self.assertRaises((RuntimeError, OSError)):
            codex.read_token()

    def test_missing_file(self):
        self.path.unlink()

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_multiple_files(self):
        (self.root / "norion-nexus-extra.token").touch()

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_expired(self):
        timestamp = (
            time.time()
            - codex.settings.token_lifetime_seconds
            - 1
        )

        os.utime(self.path, (timestamp, timestamp))

        with self.assertRaisesRegex(RuntimeError, "expired"):
            codex.read_token()

    def test_permissions(self):
        self.path.chmod(0o644)

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_symlink(self):
        target = self.path.rename(self.root / "target")
        self.path.symlink_to(target)

        with self.assertRaises(OSError):
            codex.read_token()

    def test_invalid_token(self):
        self.path.write_text("invalid")

        with self.assertRaisesRegex(RuntimeError, "format"):
            codex.read_token()

    def test_tunnel_credential(self):
        self.path.rename(
            self.root / "norion-nexus-tunnel-123-test.token"
        )

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_tunnel_environment(self):
        os.environ["NEXUS_TUNNEL_HOST"] = (
            "norion-test.trycloudflare.com"
        )

        with self.assertRaises(RuntimeError):
            codex.read_token()

    def test_missing_codex(self):
        with patch(
            "shutil.which",
            return_value=None,
        ), self.assertRaises(SystemExit):
            codex.main()


if __name__ == "__main__":
    unittest.main()
