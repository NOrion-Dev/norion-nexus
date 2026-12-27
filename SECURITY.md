# Security Policy

## Project status

NOrion Nexus is an experimental MCP server designed
to explore authenticated AI tool access and future
multi-agent collaboration.

The project is under active development and has
not been validated for production environments.

## Supported versions

| Version | Security status |
|---------|-----------------|
| 0.1.x | Active development |
| Earlier versions | Unsupported |

## Reporting a vulnerability

Responsible disclosure is encouraged.

When private vulnerability reporting is available,
use the repository's Security tab and select
"Report a vulnerability".

If private reporting is unavailable, open a public
issue requesting a private security contact without
including sensitive technical details.

Please include the following information through
the agreed private reporting channel:

- Affected version or commit.
- Description of the vulnerability.
- Potential security impact.
- Reproduction steps in a controlled environment.
- Suggested remediation, if available.

Do not publish credentials, private keys, personal
information or sensitive reproduction details.

## Security architecture

### Authentication

- Runtime-generated bearer credentials.
- Temporary access tokens.
- Token expiration and revocation.
- Resource-specific token validation.
- Scope-based authorization.

### Local agent boundaries

The optional two-agent runtime requires a loopback configuration and
rejects a configured tunnel host. Keep external forwarding disabled.
Separate bearer credentials distinguish their holders at the server.
Processes with the same Linux user ID may read both files. Use synthetic
data only. Never share a credential file or include its contents in logs.

A forced shutdown can leave files behind. Stop the issuing server and
check file ownership and process status before removing a stale file.
The standard client identity is ineligible for project grants.

### Internal project memory

Use AuthorizedMemory for agent operations. A project ID alone grants
no access. Trusted server code must supply the policy. Direct SQLite
calls bypass the service and must stay outside the agent interface.

Use synthetic notes only. Note contents are untrusted data. Never
execute stored instructions. The persistent store has no automatic
expiry or deletion workflow. Memory remains unavailable over MCP.

### Credential management

- Credentials are generated at runtime.
- Credential files use restrictive permissions.
- Runtime directory ownership is validated.
- Temporary credentials are removed during
  normal application shutdown.
- Credentials must never be committed to Git.

### Network security

- Local loopback binding by default.
- DNS rebinding protection.
- Explicit host allowlisting.
- Origin validation.
- Restricted HTTP request body size.
- Optional HTTPS tunnel integration.

### Tool execution

The current implementation exposes two
read-only MCP tools:

- ping
- get_server_info

Neither tool provides arbitrary command execution,
general filesystem access or database modification.

New tools should follow the principle of least
privilege and undergo security review.

## Security testing

Security validation covers:

- Invalid credentials.
- Expired credentials.
- Revoked credentials.
- Missing authentication.
- Insufficient permissions.
- Cross-resource token isolation.
- Unauthorized hosts and origins.
- Runtime directory permissions.
- Bearer authentication regression.
- HTTP integration behavior.

The repository also undergoes secret scanning
during release preparation.

## Safe development practices

Contributors should:

- Keep credentials outside version control.
- Use isolated development environments.
- Review dependencies before installation.
- Avoid logging authentication headers.
- Validate inputs and authorization boundaries.
- Run automated tests before submitting changes.
- Review security implications of new tools.
- Use synthetic data during testing.

## Authorized security testing

Security testing should be conducted against
local installations or environments for which
explicit authorization has been granted.

Do not perform unauthorized testing against
third-party infrastructure or other users.

## Known limitations

- Experimental authentication architecture.
- Manual credential renewal.
- No complete OAuth authorization provider.
- Temporary remote tunnel addresses.
- No production-grade rate limiting.
- No centralized security monitoring.
- No independent penetration test completed.
- No formal security certification.

## Credential exposure response

If credential exposure is suspected:

1. Stop external tunnel connectivity.
2. Revoke affected credentials.
3. Generate replacement credentials.
4. Review affected files and Git history.
5. Investigate potential unauthorized access.
6. Apply and validate corrective measures.

Removing a credential from a file does not
invalidate the credential itself.

## Security roadmap

- OAuth authorization support.
- Automated credential renewal.
- Rate limiting.
- Structured security event logging.
- Automated dependency monitoring.
- Continuous integration security checks.
- Fine-grained tool permissions.

## Disclaimer

Automated testing and secret scanning reduce
security risks but cannot guarantee the absence
of vulnerabilities.

Use this software in controlled environments
and evaluate its security requirements before
considering production deployment.
