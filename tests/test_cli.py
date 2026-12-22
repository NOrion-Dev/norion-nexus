"""Tests for the NOrion Nexus application entry point."""

from contextlib import redirect_stdout
from io import StringIO
import os
import stat
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from norion_nexus import main, get_runtime_directory


class TestCLI(unittest.TestCase):

    def test_missing_runtime_directory(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                get_runtime_directory()

    def test_insecure_runtime_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o755)

            with patch.dict(
                os.environ,
                {"XDG_RUNTIME_DIR": directory},
            ):
                with self.assertRaises(RuntimeError):
                    get_runtime_directory()

    def test_valid_runtime_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)

            with patch.dict(
                os.environ,
                {"XDG_RUNTIME_DIR": directory},
            ):
                self.assertEqual(
                    get_runtime_directory(),
                    Path(directory),
                )


    def startup_output(self, host):
        with tempfile.TemporaryDirectory() as directory:
            env = {
                "XDG_RUNTIME_DIR": directory,
                "NEXUS_TUNNEL_HOST": host,
            }
            output = StringIO()

            with patch.dict(os.environ, env), redirect_stdout(output):
                with patch("norion_nexus.uvicorn.run") as run:
                    main()
                    run.assert_called_once()
                    self.assertEqual(
                        run.call_args.kwargs["host"],
                        "127.0.0.1",
                    )

            return output.getvalue()

    def test_local_output(self):
        output = self.startup_output("")
        self.assertIn(
            "MCP resource: http://127.0.0.1:8000/mcp",
            output,
        )
        self.assertIn("Tunnel host: not configured", output)

    def test_tunnel_output(self):
        output = self.startup_output(
            "norion-test.trycloudflare.com"
        )
        self.assertIn(
            "Local endpoint: http://127.0.0.1:8000/mcp",
            output,
        )
        self.assertIn(
            "MCP resource: https://norion-test.trycloudflare.com/mcp",
            output,
        )
        self.assertIn(
            "Tunnel host: configured (connectivity unverified)",
            output,
        )
        self.assertNotIn("External access: disabled", output)

    def test_invalid_tunnel_output(self):
        with self.assertRaises(ValueError):
            self.startup_output("example.invalid")

    def test_secure_server_startup(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)

            def check_startup(app, **kwargs):
                self.assertEqual(kwargs["host"], "127.0.0.1")
                self.assertEqual(kwargs["port"], 8000)
                self.assertFalse(kwargs["proxy_headers"])

                files = list(Path(directory).glob("*.token"))

                self.assertEqual(len(files), 1)

                mode = stat.S_IMODE(files[0].stat().st_mode)

                self.assertEqual(mode, 0o600)
                self.assertGreater(files[0].stat().st_size, 0)

            with patch.dict(
                os.environ,
                {"XDG_RUNTIME_DIR": directory},
            ):
                with patch(
                    "norion_nexus.uvicorn.run",
                    side_effect=check_startup,
                ) as run:
                    main()
                    run.assert_called_once()

            self.assertEqual(
                list(Path(directory).glob("*.token")),
                [],
            )


if __name__ == "__main__":
    unittest.main()
