"""Local Nexus lifecycle check. Never print credentials or HTTP bodies."""
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time

os.environ.pop("NEXUS_TUNNEL_HOST", None)
os.environ.pop("NEXUS_MCP_TOKEN", None)
from norion_nexus.codex import read_token, owns_listener
from norion_nexus.config import settings

HOST, PORT = "127.0.0.1", 8000


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def free_port():
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, PORT))


def check(token, expected, tool=None):
    conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = {"jsonrpc": "2.0", "id": 1,
            "method": "tools/call" if tool else "tools/list",
            "params": {"name": tool, "arguments": {}} if tool else {}}
    try:
        conn.request("POST", "/mcp", json.dumps(body), headers)
        response = conn.getresponse()
        require(response.status == expected, f"Unexpected HTTP {response.status}, expected {expected}")
        if expected == 401:
            return
        reply = json.loads(response.read())
        require("result" in reply and "error" not in reply, "MCP request failed")
        result = reply["result"]
        if not tool:
            names = sorted(item["name"] for item in result["tools"])
            require(names == ["get_server_info", "ping"], "Unexpected tool list")
        else:
            require(not result.get("isError"), "Tool error")
            value = result["content"][0]["text"]
            if tool == "ping":
                require(value == "NOrion Nexus is online.", "Unexpected ping")
            else:
                info = json.loads(value)
                require(info["name"] == "NOrion Nexus" and info["status"] == "online",
                        "Unexpected server info")
    finally:
        conn.close()


def cycle(root, previous):
    free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "norion_nexus.agent_runtime"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        for _ in range(150):
            require(proc.poll() is None, "Server stopped during startup")
            try:
                first = read_token()
            except (RuntimeError, OSError):
                time.sleep(0.1)
                continue
            break
        else:
            raise RuntimeError("Server readiness timeout")
        local, = root.glob("norion-nexus-local-*.token")
        reviewer, = root.glob("norion-reviewer-*/*.token")
        for file in (local, reviewer):
            info = file.lstat()
            require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
                    and info.st_uid == os.getuid() and info.st_nlink == 1
                    and owns_listener(proc.pid, info), "Credential validation failed")
        require(stat.S_IMODE(reviewer.parent.lstat().st_mode) == 0o700, "Directory permissions")
        second = reviewer.read_text(encoding="ascii")
        require(first == local.read_text() and first != second and len(second) == 43,
                "Credential selection failed")
        print("Distinct credentials, file permissions and listener ownership OK")
        check(None, 401)
        check("invalid", 401)
        print("Missing and invalid credentials: 401")
        for old in previous:
            check(old, 401)
        if previous:
            print("Both previous credentials after restart: 401")
        for label, token in (("codex", first), ("reviewer", second)):
            check(token, 200)
            check(token, 200, "ping")
            check(token, 200, "get_server_info")
            print(label, "tools/list, ping, get_server_info: 200 OK")
        return first, second
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise RuntimeError("Graceful shutdown timed out")
        require(not any(root.iterdir()), "Runtime did not clean up its files")
        free_port()
        print("Credentials remaining: 0. Port available.")


def main():
    require((settings.host, settings.port, settings.endpoint) == (HOST, PORT, "/mcp"),
            "Unexpected server configuration")
    with tempfile.TemporaryDirectory(prefix="nexus-check-") as temp:
        os.environ["XDG_RUNTIME_DIR"] = temp
        root = Path(temp)
        print("=== FIRST START ===")
        old = cycle(root, ())
        print("=== RESTART ===")
        cycle(root, old)
    print("=== LOCAL AGENT CHECK PASSED ===")


if __name__ == "__main__":
    main()
