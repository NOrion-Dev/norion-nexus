"""NOrion Nexus application entry point."""

import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

import uvicorn

from norion_nexus.config import settings
from norion_nexus.security.resource import get_resource_url


def get_runtime_directory() -> Path:
    """Validate the private Linux runtime directory."""

    runtime = os.environ.get("XDG_RUNTIME_DIR")

    if not runtime:
        raise RuntimeError("XDG_RUNTIME_DIR is not configured.")

    directory = Path(runtime)

    if not directory.is_absolute() or directory.is_symlink():
        raise RuntimeError("Invalid runtime directory.")

    info = directory.stat()

    if not stat.S_ISDIR(info.st_mode):
        raise RuntimeError("Runtime path is not a directory.")

    if info.st_uid != os.getuid():
        raise RuntimeError("Invalid runtime directory owner.")

    if stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError("Runtime directory is not private.")

    return directory


def main() -> None:
    """Start the authenticated local MCP server."""

    from norion_nexus.server import (
        create_app,
        create_server,
    )
    from norion_nexus.security.token_verifier import (
        LocalTokenVerifier,
    )

    runtime_directory = get_runtime_directory()

    verifier = LocalTokenVerifier()
    server = create_server(verifier)
    app = create_app(server)
    mode = "local" if get_resource_url() == settings.resource_url else "tunnel"

    try:
        with NamedTemporaryFile(
            mode="w",
            prefix=f"norion-nexus-{mode}-{os.getpid()}-",
            suffix=".token",
            dir=runtime_directory,
            encoding="utf-8",
        ) as credential:

            os.fchmod(credential.fileno(), 0o600)

            credential.write(verifier.issue_token())
            credential.flush()

            print("NOrion Nexus - Local Development")
            print(f"Local endpoint: {settings.resource_url}")
            resource = get_resource_url()
            print(f"MCP resource: {resource}")
            print(f"Credential file: {credential.name}")
            print("Authentication: enabled")
            if resource == settings.resource_url:
                print("Tunnel host: not configured")
            else:
                print("Tunnel host: configured (connectivity unverified)")
            print(f"Token lifetime: {settings.token_lifetime_seconds} seconds")

            uvicorn.run(
                app,
                host=settings.host,
                port=settings.port,
                log_level="info",
                proxy_headers=False,
                access_log=False,
            )

    finally:
        verifier.revoke_token()
