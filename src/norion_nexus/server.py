
"""NOrion Nexus - MCP Server."""

from mcp.server.mcpserver import MCPServer


mcp = MCPServer(
    name="NOrion Nexus",
    version="0.1.0",
    description="Multi-agent collaboration platform",
)


@mcp.tool()
def ping() -> str:
    """Verify that the NOrion Nexus server is available."""
    return "NOrion Nexus is online."


@mcp.tool()
def get_server_info() -> dict[str, str]:
    """Return basic information about the MCP server."""
    return {
        "name": "NOrion Nexus",
        "version": "0.1.0",
        "status": "online",
        "developer": "NOrionDev",
    }
