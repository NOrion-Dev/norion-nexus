# NOrion Nexus

![Python](https://img.shields.io/badge/Python-3.14-3776AB)
![MCP](https://img.shields.io/badge/MCP-2.3.0-222222)
![Tests](https://img.shields.io/badge/Tests-150%20Passed-2EA043)
![Status](https://img.shields.io/badge/Status-Experimental-orange)
![Version](https://img.shields.io/badge/Version-0.1.0-blue)

An experimental Model Context Protocol (MCP) server
for controlled AI tool access and future multi-agent
collaboration.

NOrion Nexus provides an authenticated communication
layer that allows compatible AI clients to discover
and invoke explicitly registered tools through HTTP.

The project explores backend engineering, authentication,
network security and AI interoperability using Python.

## Project highlights

- Authenticated MCP server built with Python.
- Successful remote integration with Claude.
- Resource-bound bearer token verification.
- Token expiration, rotation and revocation.
- Scope-based authorization.
- DNS rebinding protection.
- Restricted host and origin validation.
- Temporary HTTPS connectivity through Cloudflare Tunnel.
- Local Codex CLI launcher for Linux.
- Project-scoped SQLite persistence for internal use.
- Transactional schema initialization and rollback.
- Private local database storage on Linux.
- 150 automated tests covering application and security behavior.
- Architecture Decision Records (ADRs).

## Architecture

```mermaid
flowchart TD
    A[Claude MCP Client] -->|HTTPS| B[Cloudflare Tunnel]
    B --> C[Uvicorn and Starlette]
    D[Local Codex CLI] -->|HTTP| C
    C --> E[Bearer Authentication]
    E --> F[Resource and Scope Validation]
    F --> G[MCP Server]
    G --> H[ping]
    G --> I[get_server_info]

    style E fill:#124734,color:#ffffff
    style F fill:#124734,color:#ffffff
    style G fill:#15365c,color:#ffffff
```

The server listens on the local loopback interface.
Remote connectivity is optional and requires an
explicitly configured tunnel hostname.

## Technology stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Backend development |
| MCP Python SDK 2.3.0 | Protocol implementation |
| Starlette | ASGI application |
| Uvicorn | HTTP server |
| uv | Dependency and environment management |
| Cloudflare Tunnel | Temporary HTTPS connectivity |
| unittest | Automated testing |
| Gitleaks | Repository secret scanning |
| Git | Version control |

## Security architecture

### Authentication

Bearer credentials are generated at runtime and
validated before protected MCP operations.

The current implementation includes:

- Temporary credentials with a 15-minute lifetime.
- In-memory token verification.
- Token revocation and rotation.
- Resource-specific token validation.
- Restricted credential file permissions.
- Credential cleanup during normal shutdown.

### Transport security

- Local loopback binding by default.
- Explicit host allowlisting.
- Origin validation.
- DNS rebinding protection.
- Restricted request body size.
- Explicit tunnel hostname validation.

### Authorization

The current server requires the `nexus:read` scope.

Only explicitly registered tools are exposed.
The available tools do not provide shell execution
or general filesystem access.

## Available MCP tools

| Tool | Description | Access |
|---|---|---|
| `ping` | Checks server availability | Read-only |
| `get_server_info` | Returns server metadata | Read-only |

### Example response

```json
{
  "name": "NOrion Nexus",
  "version": "0.1.0",
  "status": "online",
  "developer": "NOrionDev"
}
```

## Getting started

### Requirements

- Linux with a private XDG runtime directory
- Python 3.14 or compatible newer version
- uv
- Git

### Installation

```bash
git clone https://github.com/NOrion-Dev/norion-nexus.git
cd norion-nexus
uv sync --locked
```

### Start the local server

```bash
uv run norion-nexus
```

Default endpoint:

```text
http://127.0.0.1:8000/mcp
```

The application creates a temporary credential file
inside the user's private runtime directory.

Never commit credentials or include bearer tokens
in URLs, screenshots or public documentation.

## Two local identities (experimental)

For a local development session on Linux, stop the standard server first.
Keep tunnels disconnected and run this command from the repository root.

```bash
env -u NEXUS_TUNNEL_HOST uv run --locked python -m norion_nexus.agent_runtime
```

The server issues separate temporary credentials for `codex` and
`reviewer`. These labels identify credentials. They do not prove which
application holds a credential. Both can call only `ping` and
`get_server_info`. Neither grants access to project notes.

The Codex launcher selects the top-level credential. The reviewer file
uses a separate private directory under the same Linux account.
Processes running as that user may read both files. Stop with Ctrl+C
and restart to renew the credentials. The standard startup is unchanged.

See [ADR-007](docs/ADR/ADR-007.md) for the policy and its limits.

## Persistent memory

NOrion Nexus includes an internal SQLite persistence layer
for storing project-specific notes across process restarts.

The current implementation supports:

- Project creation with UUID identifiers.
- Append-only memory entries.
- Project-scoped retrieval.
- UTC timestamps.
- Bounded queries and entry sizes.
- Transactional schema initialization.
- Foreign key enforcement.
- Private Linux storage permissions.

The default database location is:

    ~/.local/share/norion-nexus/memory.sqlite3

An absolute XDG_DATA_HOME overrides the default data directory.

The database is created when the storage layer is opened.
Database files remain outside the Git repository.

### SQLite schema upgrade

Opening storage upgrades a recognized version 1 database to version 2
in one transaction. Before opening a persistent store, keep a private,
verified backup outside the repository. Older builds reject version 2.
Changing the Git branch does not revert a migrated database.

Existing notes retain their identifiers, bodies and timestamps.
The new author_agent_id and expires_at fields are nullable as a pair.
The current note service still leaves both fields unset. Authorship,
expiration filtering and deletion remain pending. Use synthetic data only.
See [ADR-009](docs/ADR/ADR-009.md) for the proposed lifecycle.

The storage layer has been validated across independent
Python processes using synthetic data.

[AuthorizedMemory](docs/ADR/ADR-008.md) checks the credential, project
and operation before opening SQLite. A writer can append a note and a
separate reader can retrieve it after the writer exits. The test uses
synthetic data and a temporary database.

Direct storage calls bypass this internal service. No MCP tool can read
or append notes.

SQLite contents are not encrypted at rest by default.

See [ADR-006](docs/ADR/ADR-006.md) for implementation details.

## Testing

Run the automated test suite:

```bash
uv run --locked python -m unittest discover -s tests -v
```

### Validation results

Last documented validation: December 27, 2026.

| Test category | Passed |
|---|---:|
| Token security | 8 |
| Transport security | 5 |
| HTTP security integration | 10 |
| CLI and credential lifecycle | 7 |
| Tunnel security | 8 |
| Tunnel HTTP integration | 4 |
| Resource identity | 6 |
| Resource isolation | 6 |
| Resource-bound verification | 8 |
| Bearer authentication regression | 6 |
| Codex CLI launcher | 12 |
| SQLite schema migrations | 14 |
| Storage security and persistence | 8 |
| Project memory operations | 6 |
| Project permissions | 8 |
| Agent credential verification | 9 |
| Agent HTTP integration | 5 |
| Agent runtime | 7 |
| Authorized memory operations | 12 |
| Cross-process note retrieval | 1 |
| **Total** | **150** |

The repository history was also scanned using Gitleaks
v8.30.1. No secrets were detected in the nine commits
reviewed during the December 22, 2026 audit.

These results represent a point-in-time validation
and do not guarantee the absence of vulnerabilities.

## Claude integration

Remote interoperability was validated with Claude
using a temporary Cloudflare Tunnel and bearer
authentication on December 21, 2026.

| Operation | Result |
|---|---|
| Unauthenticated request rejection | HTTP 401 |
| MCP initialization | HTTP 200 |
| Initialization notification | HTTP 202 |
| Tool discovery | HTTP 200 |
| Authenticated ping | Successful |
| Server metadata retrieval | Successful |
| Claude connector integration | Successful |

The integration was tested with the
2025-06-18 MCP protocol version.

## Local Codex CLI integration

On Linux, open two terminals in the project root under the same user.
Use a trusted Codex CLI installation on your PATH and sign in first.
The launcher needs a private XDG runtime directory and access to Linux
process information under `/proc`.

Start Nexus in the first terminal and wait for the server to listen.

```bash
env -u NEXUS_TUNNEL_HOST uv run --locked norion-nexus
```

Start the client in the second terminal.

```bash
env -u NEXUS_TUNNEL_HOST uv run --locked norion-codex
```

In Codex, run `/mcp` and look for `norion_nexus` with two tools.
Ask it to call `ping` and `get_server_info` using only that server.
The launcher reads the temporary credential automatically. Never paste
the token into a prompt. The default lifetime is 15 minutes. To renew it,
exit Codex, stop Nexus with Ctrl+C and repeat both commands.

The launcher disables shell snapshots and enables default environment
exclusions for this session. Commands may lose access to variables whose
names contain `TOKEN`, `KEY` or `SECRET`. The launcher leaves custom
exclusion lists untouched. Codex itself receives the credential. Use a
trusted client configuration. The two-tool limit applies only to Nexus.

See the [manual test](docs/testing.md#local-codex-cli-validation) and
[launcher design](docs/ADR/ADR-005.md) for details.

## Project structure

```text
norion-nexus/
├── docs/
│   ├── ADR/
│   ├── architecture.md
│   └── testing.md
├── src/
│   └── norion_nexus/
│       ├── __init__.py
│       ├── agent_runtime.py
│       ├── authorized_memory.py
│       ├── codex.py
│       ├── config.py
│       ├── memory.py
│       ├── migrations.py
│       ├── server.py
│       ├── storage.py
│       └── security/
│           ├── agent_verifier.py
│           ├── project_access.py
│           ├── resource.py
│           ├── resource_verifier.py
│           ├── token_verifier.py
│           └── transport.py
├── tests/
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
├── SECURITY.md
└── README.md
```

## Documentation

- [Security policy](SECURITY.md)

- [System architecture](docs/architecture.md)
- [Testing documentation](docs/testing.md)
- [Architecture Decision Records](docs/ADR/)

## Current limitations

- Experimental development environment.
- Manual credential renewal.
- Temporary tunnel addresses.
- No complete OAuth authorization provider.
- Persistent memory is internal and unavailable through MCP tools.
- No autonomous agent-to-agent communication.
- No production deployment validation.

## Roadmap

- [x] Local MCP server implementation
- [x] Bearer authentication
- [x] Resource isolation
- [x] Transport security
- [x] Remote HTTPS connectivity
- [x] Claude connector integration
- [x] Local Codex CLI integration on Linux
- [x] Internal project-scoped SQLite persistence
- [x] Local agent identities and internal project permission checks
- [x] Enforce per-project permissions in the internal note service
- [ ] Define retention, deletion, backup handling and note authorship
- [ ] Authorized shared memory through MCP
- [ ] Controlled inter-agent messaging
- [ ] OAuth authorization and credential renewal
- [ ] Agent orchestration
- [ ] Continuous integration and automated security scans

## Author

**NOrionDev**

Backend Development · AI Integration · Security Engineering

[GitHub Profile](https://github.com/NOrion-Dev)
