"""Transport security configuration tests."""

import unittest

from norion_nexus.security.transport import build_transport_security


class TestTransportSecurity(unittest.TestCase):

    def setUp(self):
        self.security = build_transport_security()

    def test_dns_rebinding_enabled(self):
        self.assertTrue(
            self.security.enable_dns_rebinding_protection
        )

    def test_allowed_hosts(self):
        self.assertCountEqual(
            self.security.allowed_hosts,
            ["127.0.0.1:8000", "localhost:8000"],
        )

    def test_allowed_origins(self):
        self.assertCountEqual(
            self.security.allowed_origins,
            [
                "http://127.0.0.1:8000",
                "http://localhost:8000",
            ],
        )

    def test_no_host_wildcards(self):
        for host in self.security.allowed_hosts:
            self.assertNotIn("*", host)

    def test_no_origin_wildcards(self):
        for origin in self.security.allowed_origins:
            self.assertNotIn("*", origin)


if __name__ == "__main__":
    unittest.main()
