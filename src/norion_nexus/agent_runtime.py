"""Opt-in local development server with two temporary agent identities."""

import os
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import uvicorn

from norion_nexus import get_runtime_directory
from norion_nexus.config import settings
from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.security.transport import get_tunnel_host


def _provision(stack, auth, agent, directory, prefix) -> Path:
    stream = stack.enter_context(NamedTemporaryFile(
        mode="w", encoding="ascii", prefix=prefix, suffix=".token", dir=directory
    ))
    os.fchmod(stream.fileno(), 0o600)
    stream.write(auth.issue_token(agent))
    stream.flush()
    return Path(stream.name)


def main() -> None:
    """Start a loopback-only server. Keep the normal entry point unchanged."""
    if settings.host != "127.0.0.1" or get_tunnel_host():
        raise RuntimeError("Agent development mode requires local configuration.")
    runtime = get_runtime_directory()
    if any(runtime.glob("norion-nexus-*.token")):
        raise RuntimeError("Existing Nexus credential. Check the active server.")

    from norion_nexus.server import create_app, create_server

    auth = AgentVerifier(("codex", "reviewer"), settings.resource_url)
    with ExitStack() as stack:
        stack.callback(auth.revoke_all)
        app = create_app(create_server(auth))
        private = stack.enter_context(TemporaryDirectory(
            prefix="norion-reviewer-", dir=runtime
        ))
        codex = _provision(
            stack, auth, "codex", runtime, f"norion-nexus-local-{os.getpid()}-"
        )
        reviewer = _provision(stack, auth, "reviewer", private, "reviewer-")
        print(f"Local MCP resource: {settings.resource_url}")
        print(f"Codex credential file: {codex}")
        print(f"Reviewer credential file: {reviewer}")
        print(f"Token lifetime: {settings.token_lifetime_seconds} seconds")
        uvicorn.run(
            app, host=settings.host, port=settings.port, log_level="info",
            proxy_headers=False, access_log=False,
        )


if __name__ == "__main__":
    main()
