"""Internal, credential-checked access to project notes."""

from norion_nexus import memory
from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.security.project_access import Operation, ProjectPolicy
from norion_nexus.storage import open_database


class AuthorizedMemory:
    """Trusted application code supplies the verifier and policy."""

    def __init__(self, verifier: AgentVerifier, policy: ProjectPolicy):
        self._verifier = verifier
        self._policy = policy

    def replace_policy(self, policy: ProjectPolicy) -> None:
        """Replace the server-owned snapshot for subsequent calls."""
        self._policy = policy

    async def add_note(
        self, *, token: str, project_id: str, body: str
    ) -> memory.Note:
        await self._verifier.authorize(
            token, self._policy, project_id, Operation.APPEND
        )
        with open_database() as db:
            return memory.add_note(db, project_id, body)

    async def get_note(
        self, *, token: str, project_id: str, entry_id: str
    ) -> memory.Note | None:
        await self._verifier.authorize(
            token, self._policy, project_id, Operation.READ
        )
        with open_database() as db:
            return memory.get_note(db, project_id, entry_id)

    async def recent_notes(
        self, *, token: str, project_id: str, limit: int = 20
    ) -> list[memory.Note]:
        await self._verifier.authorize(
            token, self._policy, project_id, Operation.READ
        )
        with open_database() as db:
            return memory.recent_notes(db, project_id, limit)
