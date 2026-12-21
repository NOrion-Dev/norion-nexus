"""HTTP transport security for NOrion Nexus."""

import os
import re

from mcp.server.transport_security import TransportSecuritySettings

from norion_nexus.config import settings


def get_tunnel_host() -> str | None:
    """Validate an explicitly configured Cloudflare hostname."""

    host = os.environ.get("NEXUS_TUNNEL_HOST", "").strip().lower()

    if not host:
        return None

    pattern = (
        r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
        r"\.trycloudflare\.com"
    )

    if not re.fullmatch(pattern, host):
        raise ValueError("Invalid Cloudflare tunnel hostname.")

    return host


def build_transport_security() -> TransportSecuritySettings:
    """Build restricted HTTP transport security settings."""

    allowed_hosts = [
        f"{settings.host}:{settings.port}",
        f"localhost:{settings.port}",
    ]

    allowed_origins = [
        f"http://{settings.host}:{settings.port}",
        f"http://localhost:{settings.port}",
    ]

    tunnel_host = get_tunnel_host()

    if tunnel_host:
        allowed_hosts.append(tunnel_host)

    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed_hosts,
        allowed_origins=allowed_origins,
    )
