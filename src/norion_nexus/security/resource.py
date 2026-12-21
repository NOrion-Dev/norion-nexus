"""Resource identity management for NOrion Nexus."""

from norion_nexus.config import settings
from norion_nexus.security.transport import get_tunnel_host


def get_resource_url() -> str:
    """Resolve the canonical MCP resource URL."""

    tunnel_host = get_tunnel_host()

    if tunnel_host:
        return f"https://{tunnel_host}{settings.endpoint}"

    return settings.resource_url
