"""Resource-bound bearer token verification."""

from mcp.server.auth.provider import AccessToken, TokenVerifier


class ResourceBoundVerifier:
    """Restrict verified tokens to one expected MCP resource."""

    def __init__(
        self,
        verifier: TokenVerifier,
        expected_resource: str,
    ) -> None:
        if not expected_resource or not expected_resource.strip():
            raise ValueError("Expected resource cannot be empty.")

        self._verifier = verifier
        self._expected_resource = expected_resource

    async def verify_token(
        self,
        token: str,
    ) -> AccessToken | None:
        """Verify credentials and enforce resource isolation."""

        access_token = await self._verifier.verify_token(token)

        if access_token is None:
            return None

        if access_token.resource != self._expected_resource:
            return None

        return access_token
