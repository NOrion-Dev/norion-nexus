"""Start Codex with the active local Nexus server on Linux."""

import os
import re
import shutil
import stat
import sys
import time
from pathlib import Path

from norion_nexus import get_runtime_directory
from norion_nexus.config import settings
from norion_nexus.security.transport import get_tunnel_host


def owns_listener(pid: int, credential: os.stat_result) -> bool:
    """Match the local IPv4 listener to the credential issuer."""

    host = int.from_bytes(bytes((127, 0, 0, 1)), sys.byteorder)
    address = f"{host:08X}:{settings.port:04X}"

    sockets = set()

    for row in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        fields = row.split()

        if fields[1] == address and fields[3] == "0A":
            sockets.add(f"socket:[{fields[9]}]")

    if len(sockets) != 1:
        return False

    has_file = False
    has_listener = False

    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            if os.readlink(fd) in sockets:
                has_listener = True
            elif os.path.samestat(fd.stat(), credential):
                has_file = True
        except FileNotFoundError:
            continue

    return has_file and has_listener


def read_token() -> str:
    """Validate and read the active local credential."""

    if settings.host != "127.0.0.1" or get_tunnel_host():
        raise RuntimeError("Use local mode without NEXUS_TUNNEL_HOST.")

    directory = get_runtime_directory()

    candidates = list(directory.glob("norion-nexus-*.token"))

    if len(candidates) != 1:
        raise RuntimeError("Expected exactly one Nexus credential.")

    path = candidates[0]

    match = re.fullmatch(
        r"norion-nexus-local-([1-9][0-9]*)-[\w-]+\.token",
        path.name,
    )

    if not match:
        raise RuntimeError("Restart the updated Nexus server in local mode.")

    fd = os.open(
        path,
        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
    )

    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)

        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
        ):
            raise RuntimeError("Unsafe credential file.")

        age = time.time() - info.st_mtime

        if not 0 <= age < settings.token_lifetime_seconds:
            raise RuntimeError("Credential expired or clock mismatch.")

        if not owns_listener(int(match[1]), info):
            raise RuntimeError(
                "Credential issuer is not listening on the Nexus port."
            )

        token = stream.read(44)

        if not re.fullmatch(rb"[A-Za-z0-9_-]{43}", token):
            raise RuntimeError("Invalid credential format.")

        return token.decode("ascii")


def main() -> None:
    """Launch Codex with temporary MCP configuration."""

    executable = shutil.which("codex")

    if not executable:
        raise SystemExit("Codex CLI not found on PATH.")

    try:
        token = read_token()

        args = [
            executable,
            "-c",
            f'mcp_servers.norion_nexus.url="{settings.resource_url}"',
            "-c",
            'mcp_servers.norion_nexus.bearer_token_env_var="NEXUS_MCP_TOKEN"',
            "-c",
            'mcp_servers.norion_nexus.enabled_tools=["ping","get_server_info"]',
            "-c",
            "shell_environment_policy.ignore_default_excludes=false",
            "--disable",
            "shell_snapshot",
        ]

        os.execve(
            executable,
            args,
            dict(os.environ, NEXUS_MCP_TOKEN=token),
        )

    except (RuntimeError, ValueError) as exc:
        raise SystemExit(str(exc)) from None

    except OSError as exc:
        raise SystemExit(
            f"Local Nexus startup failed (OS error {exc.errno})."
        ) from None
