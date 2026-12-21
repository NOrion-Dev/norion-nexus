"""Cloudflare transport configuration tests."""

import os
import unittest

from unittest.mock import patch

from norion_nexus.security.transport import (
    build_transport_security,
    get_tunnel_host,
)


class TestTunnelSecurity(unittest.TestCase):

    def test_local_mode_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(get_tunnel_host())

    def test_valid_cloudflare_host(self):
        host = "norion-test.trycloudflare.com"

        with patch.dict(os.environ, {"NEXUS_TUNNEL_HOST": host}):
            security = build_transport_security()
            self.assertIn(host, security.allowed_hosts)

    def test_reject_external_domain(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "example.com"},
        ):
            with self.assertRaises(ValueError):
                get_tunnel_host()

    def test_reject_wildcard(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "*.trycloudflare.com"},
        ):
            with self.assertRaises(ValueError):
                get_tunnel_host()

    def test_reject_invalid_suffix(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "test.trycloudflare.com.example.com"},
        ):
            with self.assertRaises(ValueError):
                get_tunnel_host()

    def test_reject_full_url(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "https://test.trycloudflare.com/mcp"},
        ):
            with self.assertRaises(ValueError):
                get_tunnel_host()

    def test_dns_protection_remains_enabled(self):
        with patch.dict(
            os.environ,
            {"NEXUS_TUNNEL_HOST": "test.trycloudflare.com"},
        ):
            security = build_transport_security()
            self.assertTrue(
                security.enable_dns_rebinding_protection
            )

    def test_tunnel_does_not_expand_origins(self):
        host = "test.trycloudflare.com"

        with patch.dict(os.environ, {"NEXUS_TUNNEL_HOST": host}):
            security = build_transport_security()
            self.assertNotIn(
                f"https://{host}",
                security.allowed_origins,
            )


if __name__ == "__main__":
    unittest.main()
