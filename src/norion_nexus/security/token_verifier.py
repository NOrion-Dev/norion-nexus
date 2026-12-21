"""Local token verification for NOrion Nexus."""

import hashlib
import secrets
import time

from mcp.server.auth.provider import AccessToken, TokenVerifier

from norion_nexus.config import settings
from norion_nexus.security.resource import get_resource_url


class LocalTokenVerifier(TokenVerifier):
    """Verify temporary credentials for local development."""

    def __init__(self) -> None:
        self._token_digest: bytes | None = None
        self._expires_at: int = 0
        self._resource_url = get_resource_url()

    def issue_token(self) -> str:
        """Issue a temporary token and invalidate the previous one."""

        token = secrets.token_urlsafe(32)

        self._token_digest = hashlib.sha256(
            token.encode("utf-8")
        ).digest()

        self._expires_at = (
            int(time.time()) + settings.token_lifetime_seconds
        )

        return token

    async def verify_token(self, token: str) -> AccessToken | None:
        """Validate credentials and return authorized access."""

        if not token or self._token_digest is None:
            return None

        if time.time() >= self._expires_at:
            return None

        candidate_digest = hashlib.sha256(
            token.encode("utf-8")
        ).digest()

        if not secrets.compare_digest(
            candidate_digest,
            self._token_digest,
        ):
            return None

        return AccessToken(
            token=token,
            client_id="norion-local-client",
            scopes=list(settings.required_scopes),
            expires_at=self._expires_at,
            resource=self._resource_url,
        )

    def revoke_token(self) -> None:
        """Invalidate the current token."""

        self._token_digest = None
        self._expires_at = 0
