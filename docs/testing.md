# NOrion Nexus - Testing Report

## Test Environment

- Python: 3.14.4
- MCP SDK: 2.3.0
- Operating system: Ubuntu 26.04
- Transport: Streamable HTTP
- Endpoint: http://127.0.0.1:8000/mcp
- Negotiated protocol version: 2025-06-18

## Manual Integration Tests

| ID | Test | Result |
|----|------|--------|
| T001 | MCPServer import | PASS |
| T002 | Direct function execution | PASS |
| T003 | HTTP server startup | PASS |
| T004 | MCP session initialization | PASS |
| T005 | Tool discovery | PASS |
| T006 | Remote ping invocation over localhost | PASS |
| T007 | Server information invocation | PASS |
| T008 | Structured response validation | PASS |

## Expected Results

ping:
NOrion Nexus is online.

get_server_info:
- name: NOrion Nexus
- version: 0.1.0
- status: online
- developer: NOrionDev

## SQLite version 2 validation on December 27, 2026

The full suite passed 150 tests with no failures, errors or skips on
Python 3.14.4 and SQLite 3.46.1. This includes 6 updated baseline
migration tests and 8 new version 2 tests.

```bash
uv run --locked python -m unittest discover -s tests -p 'test_migrations*.py' -v
```

Disposable fixtures covered legacy note and index preservation, repeated
initialization, rollback after an interrupted ALTER TABLE, foreign key
violations, unexpected schemas and paired metadata. The metadata check
does not establish the authenticity of an author or validate a deadline.
These tests do not report the version of a user's persistent database.

## Authorized memory validation on December 27, 2026

The regression suite passed all 142 tests with zero failures, errors or
skips. This includes the previous 129 tests, 12 internal authorization
tests and one test with two independent Python processes.

```bash
uv run --locked python -m unittest discover -s tests -p 'test_authorized_memory.py' -v
uv run --locked python -m unittest discover -s tests -p 'test_memory_processes.py' -v
```

The writer stores a unique synthetic note and exits. The parent passes
only the two project IDs and the entry ID to the reader. The reader
retrieves the note and the parent compares it with the original. Each
child creates its own test verifier, credential and policy.

The test also checks that the writer cannot list notes, the reader cannot
append or read another project, the database mode is 0600 and the
temporary directory is removed. It exercises sequential persistence.
It does not test simultaneous access, a shared identity provider, or
communication through MCP.

## Local agent validation on December 27, 2026

All 129 automated tests passed with no errors, failures or skips on
MCP SDK 2.3.0. The 29 new tests cover project permissions (8), agent
verification (9), HTTP behavior (5) and runtime cleanup (7).

### Live loopback check

With port 8000 free and tunnels disconnected, run from the project root.

```bash
uv run --locked python scripts/check_agent_runtime.py
```

This separate check starts the experimental server twice with a temporary
runtime directory. It is excluded from the automated test count.

| Observation | Result |
|---|---|
| Listener ownership, separate files and permissions | Passed |
| Missing and invalid credentials | HTTP 401 |
| Both credentials, discovery and both tools on each start | HTTP 200 |
| Both previous credentials after restart | HTTP 401 |
| Both shutdowns | Zero remaining files and port available |

The check uses HTTP requests in sequence. It does not launch interactive
assistants or exercise memory access. The automated HTTP tests separately
verify that revoking one credential leaves the other usable.

## SQLite persistence validation

Validation date: December 26, 2026.

### Environment

- Python 3.14.4
- SQLite 3.46.1
- Linux
- Schema version 1

### Automated tests

| Category | Passed |
|---|---:|
| Schema migrations | 6 |
| Private storage | 8 |
| Memory operations | 6 |
| **New tests** | **20** |
| **Complete regression suite** | **100** |

All 100 automated tests passed with zero failures,
errors or skipped tests.

### Permission compatibility

Storage initialization was validated using three
different file creation masks.

| File creation mask | Result |
|---|---|
| 002 | 8/8 passed |
| 022 | 8/8 passed |
| 077 | 8/8 passed |

### Independent process validation

Two independent Python processes used the same temporary
SQLite database.

The first process created two projects and stored a note
before terminating. The second process reopened the database
and recovered the original note.

| Validation | Result |
|---|---|
| Persistent write | PASS |
| Independent process recovery | PASS |
| Project-scoped lookup | PASS |
| Cross-project lookup returned no data | PASS |
| Database permissions | 0600 |
| Database integrity | PASS |
| Foreign key integrity | PASS |
| Temporary storage cleanup | PASS |

### Scope and limitations

The validation used synthetic records and temporary storage.

At this milestone, project-scoped queries were verified. Agent permissions
and MCP memory operations were pending.

The database does not provide encryption at rest by default.

## Local Codex CLI validation

On December 22, 2026, the Linux launcher was tested with Codex CLI
0.156.1. The full suite passed 80 tests, including 12 launcher tests.
The manual client checks below are separate from that count.

```bash
env -u NEXUS_TUNNEL_HOST -u NEXUS_MCP_TOKEN uv run --locked python -m unittest discover -s tests -p 'test_codex.py' -v
env -u NEXUS_TUNNEL_HOST -u NEXUS_MCP_TOKEN uv run --locked python -m unittest discover -s tests
```

The launcher tests use a temporary credential and a real loopback
socket. They mock process replacement, so they can run without a live
Codex session. They cover launch arguments, missing dependencies,
listener ownership, credential selection, age, permissions, symlinks,
token format and tunnel rejection.

### Manual reproduction

1. Follow the [two-terminal setup](../README.md#local-codex-cli-integration).
2. Check that `/mcp` reports two tools for `norion_nexus`.
3. Request both calls through that server only. Approve each call individually.
4. Compare the structured responses with the observations below.
5. Exit Codex with `/exit`, then stop the server with Ctrl+C.
6. Check for leftover credentials and listeners without reading token values.

```bash
find "${XDG_RUNTIME_DIR:?}" -maxdepth 1 -name 'norion-nexus-*.token' | wc -l
ss -H -ltn 'sport = :8000'
```

| Check | Observed result |
|---|---|
| Discovery | Connected with two tools |
| `ping` | `NOrion Nexus is online.` |
| `get_server_info` | NOrion Nexus, 0.1.0, online, NOrionDev |
| Both responses | `isError` was `false` |
| Normal shutdown | Zero matching files and no listener on port 8000 |

The [remote Claude test](../README.md#claude-integration) used a
separate tunnel session. These checks establish individual client
access. Shared state and communication between agents remain untested.

### Synthetic shell environment check

A separate manual check used Codex CLI 0.156.1 with Nexus disabled.
The session received three synthetic variables. An explicit exclusion
targeted `NORION_AUDIT_PRIVATE`. Both runs enabled default exclusions
with `shell_environment_policy.ignore_default_excludes=false`.
The Python command checked membership in `os.environ` without printing values.

| Variable | First run | With `--disable shell_snapshot` |
|---|---|---|
| `NORION_AUDIT_CONTROL` | Present | Present |
| `NEXUS_MCP_TOKEN` | Present | Absent |
| `NORION_AUDIT_PRIVATE` | Present | Absent |

The second run also reported `Failed to create stream fd: Operation not permitted`.
The cause remains unresolved. This check covers one command, with a custom
exclusion supplied on the command line. It does not exercise a live token,
prove isolation from other tools or test a saved user profile.

## Earlier validation records

The counts and limitations below describe earlier test runs.
The [current breakdown](../README.md#validation-results) includes
the subsequent authentication, tunnel and launcher tests.

## Automated Security Tests

Date: 2026-12-18

Branch: feature/secure-remote-access

### Token Security

| ID | Test | Result |
|---|---|---|
| T009 | Valid token | PASS |
| T010 | Invalid token | PASS |
| T011 | Empty token | PASS |
| T012 | Missing issued token | PASS |
| T013 | Expired token | PASS |
| T014 | Revoked token | PASS |
| T015 | Token rotation | PASS |
| T016 | Token permissions and resource | PASS |

### Transport Security

| ID | Test | Result |
|---|---|---|
| T017 | DNS rebinding protection | PASS |
| T018 | Allowed hosts | PASS |
| T019 | Allowed origins | PASS |
| T020 | Host wildcard restrictions | PASS |
| T021 | Origin wildcard restrictions | PASS |

### HTTP Integration Security

| ID | Test | HTTP | Result |
|---|---|---|---|
| T022 | Missing token | 401 | PASS |
| T023 | Invalid token | 401 | PASS |
| T024 | Expired token | 401 | PASS |
| T025 | Revoked token | 401 | PASS |
| T026 | Insufficient permissions | 403 | PASS |
| T027 | Invalid resource | 401 | PASS |
| T028 | Unauthorized host | 421 | PASS |
| T029 | Unauthorized origin | 403 | PASS |
| T030 | Authorized initialization | 200 | PASS |
| T031 | Authorized ping | 200 | PASS |

### Test Summary

- Automated tests: 23
- Passed: 23
- Failed: 0
- Execution time: 0.242 seconds

### Reproduction

Run from the project root:

    uv run python -m unittest discover -s tests -v

### Testing Limitations

- HTTP tests use Starlette TestClient.
- No external network connectivity was tested.
- Permission and resource mismatch tests use mocks.
- OAuth authorization is not operational.
- Only one active local token is supported.
- Production security has not been validated.

## CLI and Secure Startup Tests

Date: 2026-12-21

| ID | Test | Result |
|---|---|---|
| T032 | Missing runtime directory | PASS |
| T033 | Insecure runtime directory | PASS |
| T034 | Valid runtime directory | PASS |
| T035 | Secure server startup and cleanup | PASS |

## Automated Regression Summary

- Total automated tests: 27
- Passed: 27
- Failed: 0
- Execution time: 0.133 seconds
- Exit code: 0

## Independent HTTP Client Validation

Real HTTP communication was validated between
two independent local processes.

| ID | Test | Result |
|---|---|---|
| T036 | CLI server startup | PASS |
| T037 | Temporary credential generation | PASS |
| T038 | Unauthenticated request - HTTP 401 | PASS |
| T039 | Authenticated initialization - HTTP 200 | PASS |
| T040 | Authenticated tool discovery | PASS |
| T041 | Authenticated ping invocation | PASS |
| T042 | Authenticated server information | PASS |
| T043 | No credential files after shutdown | PASS |

## Validation Environment

- Operating system: Ubuntu 26.04 LTS
- Python: 3.14.4
- MCP SDK: 2.3.0
- Uvicorn: 0.58.0
- Transport: Streamable HTTP
- Endpoint: http://127.0.0.1:8000/mcp
- Token lifetime: 900 seconds

## Limitations of the earlier local runs

- Single active token per verifier.
- Manual restart required to issue a new token.
- No operational OAuth authorization provider.
- These local runs excluded external HTTPS and interactive clients.
- Production readiness has not been established.
