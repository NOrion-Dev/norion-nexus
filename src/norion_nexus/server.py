"""NOrion Nexus - Secured local MCP Server."""

from mcp.server.mcpserver import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.auth.settings import AuthSettings

from norion_nexus.config import settings
from norion_nexus.security.resource import get_resource_url
from norion_nexus.security.resource_verifier import ResourceBoundVerifier
from norion_nexus.security.token_verifier import LocalTokenVerifier
from norion_nexus.security.transport import build_transport_security


token_verifier = LocalTokenVerifier()


def create_server(verifier: TokenVerifier) -> MCPServer:
    """Create an MCP server with an injected token verifier."""

    auth_settings = AuthSettings(
        issuer_url="http://127.0.0.1:8000",
        resource_server_url=None,
        required_scopes=list(settings.required_scopes),
        # ResourceBoundVerifier validates the token audience.
        validate_token_resource=False,
    )

    server = MCPServer(
        name=settings.app_name,
        version=settings.app_version,
        description="Multi-agent collaboration platform",
        debug=settings.debug,
        auth=auth_settings,
        token_verifier=ResourceBoundVerifier(
            verifier,
            get_resource_url(),
        ),
    )

    server.tool()(ping)
    server.tool()(get_server_info)

    return server


def ping() -> str:
    """Verify that the NOrion Nexus server is available."""
    return "NOrion Nexus is online."


def get_server_info() -> dict[str, str]:
    """Return basic information about the MCP server."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "online",
        "developer": "NOrionDev",
    }


mcp = create_server(token_verifier)


def create_app(server: MCPServer):
    """Build the protected local HTTP application."""

    return server.streamable_http_app(
        host=settings.host,
        streamable_http_path=settings.endpoint,
        json_response=True,
        stateless_http=True,
        max_request_body_size=settings.max_request_body_size,
        transport_security=build_transport_security(),
    )
