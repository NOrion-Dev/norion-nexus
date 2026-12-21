"""HTTP transport security for NOrion Nexus."""

from mcp.server.transport_security import TransportSecuritySettings

from norion_nexus.config import settings


def build_transport_security() -> TransportSecuritySettings:
    """Restrict HTTP transport to authorized local endpoints."""

    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            f"{settings.host}:{settings.port}",
            f"localhost:{settings.port}",
        ],
        allowed_origins=[
            f"http://{settings.host}:{settings.port}",
            f"http://localhost:{settings.port}",
        ],
    )
