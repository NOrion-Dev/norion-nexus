"""Centralized configuration for NOrion Nexus."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    app_name: str = "NOrion Nexus"
    app_version: str = "0.1.0"

    host: str = "127.0.0.1"
    port: int = 8000
    endpoint: str = "/mcp"

    debug: bool = False

    max_sessions: int = 10
    session_idle_timeout: float = 900.0
    max_request_body_size: int = 1_048_576

    token_lifetime_seconds: int = 900

    required_scopes: tuple[str, ...] = (
        "nexus:read",
    )

    @property
    def resource_url(self) -> str:
        """Return the local MCP resource URL."""
        return f"http://{self.host}:{self.port}{self.endpoint}"


settings = Settings()
