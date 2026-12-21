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

## 8. Local Security Architecture

### Configuration

Centralized immutable settings are defined in config.py.

### Authentication

LocalTokenVerifier implements the MCP TokenVerifier
interface for temporary local credentials.

Features:

- Cryptographically secure token generation.
- SHA-256 token digest storage.
- Constant-time digest comparison.
- Token expiration.
- Token rotation.
- Token revocation.
- Single active token per verifier instance.

### Authorization

The initial required scope is nexus:read.

Resource validation is explicitly enabled.

### Transport Security

- DNS rebinding protection enabled.
- Explicit localhost allowlist.
- Explicit origin allowlist.
- Request body size limited to 1 MiB.
- Stateless HTTP mode.

### Application Factory

- create_server creates the configured MCP server.
- create_app creates the protected Starlette application.

### Current Limitations

- The OAuth issuer URL is a development placeholder.
- Local credentials are stored in memory.
- No remote authorization provider is configured.
- External access remains disabled.
- Session limits are not enforced in stateless mode.

### Validation

23 automated security tests passed on 2026-12-18.

## 9. Secure Application Lifecycle

### Startup

The application starts through the following command:

    uv run norion-nexus

The startup sequence includes:

1. Runtime directory validation.
2. Ownership and permission verification.
3. Local token verifier initialization.
4. MCP server creation.
5. Temporary credential generation.
6. Protected HTTP application startup.

### Credential Management

- Credentials are generated at runtime.
- Credential files use restrictive permissions (0600).
- Temporary credentials are stored outside the repository.
- Tokens expire after 900 seconds.
- Credentials are revoked during normal shutdown.
- Temporary files are removed during normal shutdown.

### Network Configuration

- Localhost binding only.
- Proxy headers disabled.
- Access logging disabled.
- Explicit host and origin restrictions.

### Validation Status

The authenticated MCP server has been successfully
tested with an independent local HTTP client.

Remote access remains pending.
