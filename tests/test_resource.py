"""Tests for MCP resource identity resolution."""

import os
import unittest
from unittest.mock import patch

from norion_nexus.security.resource import get_resource_url


class TestResourceIdentity(unittest.TestCase):

    def test_local_resource(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                get_resource_url(),
                "http://127.0.0.1:8000/mcp",
            )

    def test_remote_resource(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "norion-test.trycloudflare.com"},
        ):
            self.assertEqual(
                get_resource_url(),
                "https://norion-test.trycloudflare.com/mcp",
            )

    def test_remote_resource_requires_https(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "test.trycloudflare.com"},
        ):
            self.assertTrue(
                get_resource_url().startswith("https://")
            )

    def test_invalid_resource_host(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "example.com"},
        ):
            with self.assertRaises(ValueError):
                get_resource_url()

    def test_empty_tunnel_configuration(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": ""},
        ):
            self.assertEqual(
                get_resource_url(),
                "http://127.0.0.1:8000/mcp",
            )

    def test_resource_hostname_normalization(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "NORION.trycloudflare.com"},
        ):
            self.assertEqual(
                get_resource_url(),
                "https://norion.trycloudflare.com/mcp",
            )


if __name__ == "__main__":
    unittest.main()
