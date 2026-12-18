# NOrion Nexus - System Architecture

## 1. Purpose

Provide a controlled communication and orchestration
layer for collaboration between AI agents.

## 2. Architecture

Planned architecture:

Claude
  |
  | HTTPS
  v
Cloudflare Tunnel
  |
  v
NOrion Nexus MCP Server
  |
  +-- Tool Registry
  +-- Security Layer
  +-- Agent Orchestrator
  +-- Codex CLI Adapter
  +-- Shared Memory (SQLite)

## 3. Implemented Components

- MCPServer 2.3.0
- Streamable HTTP transport
- JSON-RPC communication
- MCP session management
- Tool discovery and invocation
- Structured responses

## 4. Local Configuration

- Host: 127.0.0.1
- Port: 8000
- Endpoint: /mcp

## 5. Security Principles

- Least privilege
- Restricted tool execution
- Explicit authorization
- Project isolation
- Protection of credentials
- No unrestricted shell access

## 6. Pending Components

- Authentication and authorization
- Secure remote connectivity
- Claude integration
- Codex CLI adapter
- Agent orchestration
- Persistent shared memory

## 7. Constraints

- No additional financial investment.
- No paid API dependencies.
- No access to unrelated projects.
- External integration feasibility must be validated.
