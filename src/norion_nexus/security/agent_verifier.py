"""Internal verifier for independently provisioned agent credentials."""

from mcp.server.auth.provider import AccessToken

from norion_nexus.security.project_access import Operation, ProjectPolicy
from norion_nexus.security.resource_verifier import ResourceBoundVerifier
from norion_nexus.security.token_verifier import LocalTokenVerifier


class AgentVerifier:
    """Use a fixed server-side registry. Never accept registration from MCP."""

    def __init__(self, agent_ids: tuple[str, ...], expected_resource: str):
        self._issuers: dict[str, LocalTokenVerifier] = {}
        self._checks: dict[str, ResourceBoundVerifier] = {}
        if not agent_ids:
            raise ValueError("Empty agent registry")
        for agent in agent_ids:
            if (
                type(agent) is not str
                or not agent
                or agent.strip() != agent
                or agent == "norion-local-client"
                or agent in self._issuers
            ):
                raise ValueError("Invalid agent registry")
            issuer = LocalTokenVerifier()
            self._issuers[agent] = issuer
            self._checks[agent] = ResourceBoundVerifier(issuer, expected_resource)

    def issue_token(self, agent: str) -> str:
        """Trusted provisioning only. Rotate just this agent's token."""
        return self._issuers[agent].issue_token()

    def revoke_token(self, agent: str) -> None:
        self._issuers[agent].revoke_token()

    def revoke_all(self) -> None:
        for issuer in self._issuers.values():
            issuer.revoke_token()

    async def verify_token(self, token: str) -> AccessToken | None:
        if type(token) is not str or not token or not token.isascii():
            return None
        for agent, check in self._checks.items():
            access = await check.verify_token(token)
            if access is not None:
                return access.model_copy(update={"client_id": agent})
        return None

    async def authorize(
        self,
        token: str,
        policy: ProjectPolicy,
        project_id: str,
        operation: Operation,
    ) -> str:
        """Recheck the credential before each internal permission decision."""
        access = await self.verify_token(token)
        if access is None:
            raise PermissionError("Project access denied")
        policy.require(
            verified_agent_id=access.client_id,
            project_id=project_id,
            operation=operation,
        )
        return access.client_id
