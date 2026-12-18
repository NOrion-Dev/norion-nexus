# NOrion Nexus

Experimental multi-agent collaboration platform.

## Vision

Enable collaboration between AI agents through a
shared communication and orchestration layer.

## Objectives

- Connect Claude and OpenAI Codex through MCP.
- Enable controlled communication between agents.
- Implement shared persistent memory.
- Maintain secure and restricted tool execution.
- Avoid additional API and infrastructure costs.

## Technology Stack

- Python 3.14
- MCP SDK 2.3.0
- uv
- Git
- Cloudflare Tunnel (planned)
- Codex CLI (planned integration)
- SQLite (planned)

## Current Status

Version: 0.1.0

The local MCP server is operational.

Validated capabilities:

- HTTP transport
- MCP session initialization
- Tool discovery
- Tool invocation
- Structured responses

Available tools:

- ping
- get_server_info

Claude and Codex integration is pending.

## Security

The server currently runs on localhost.
No external access or command execution is enabled.

## Developer

NOrionDev
