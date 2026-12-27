"""Internal project policy. Only trusted server code supplies grants and identity."""

from dataclasses import dataclass
from enum import Enum


class Operation(Enum):
    READ = "memory:read"
    APPEND = "memory:append"


@dataclass(frozen=True, slots=True)
class Grant:
    agent_id: str
    project_id: str
    operation: Operation


def _valid_id(value: object) -> bool:
    return type(value) is str and bool(value) and value.strip() == value


class ProjectPolicy:
    """Evaluate a snapshot of server-owned grants after authentication."""

    def __init__(self, grants: tuple[Grant, ...] = ()) -> None:
        for grant in grants:
            if (
                not _valid_id(grant.agent_id)
                or grant.agent_id == "norion-local-client"
                or not _valid_id(grant.project_id)
                or not isinstance(grant.operation, Operation)
            ):
                raise ValueError("Invalid project grant")
        self._grants = frozenset(grants)

    def require(
        self,
        *,
        verified_agent_id: str | None,
        project_id: str,
        operation: Operation,
    ) -> None:
        """Reject unknown identities, projects and operations uniformly."""
        if (
            not _valid_id(verified_agent_id)
            or verified_agent_id == "norion-local-client"
            or not _valid_id(project_id)
            or not isinstance(operation, Operation)
            or Grant(verified_agent_id, project_id, operation) not in self._grants
        ):
            raise PermissionError("Project access denied")
