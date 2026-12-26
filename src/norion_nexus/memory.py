"""Internal project notes. Callers must authorize project access."""

from datetime import UTC, datetime
from sqlite3 import Connection
from typing import NamedTuple
from uuid import uuid4


class Note(NamedTuple):
    """Immutable project memory entry."""

    entry_id: str
    body: str
    created_at: str


def _now() -> str:
    """Return a UTC timestamp."""

    return datetime.now(UTC).isoformat(
        timespec="microseconds"
    )


def create_project(db: Connection, name: str) -> str:
    """Create a project with an opaque identifier."""

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Project name required")

    project_id = uuid4().hex

    db.execute(
        "INSERT INTO projects "
        "(project_id, name, created_at) "
        "VALUES (?, ?, ?)",
        (project_id, name.strip(), _now()),
    )

    return project_id


def add_note(
    db: Connection,
    project_id: str,
    body: str,
) -> Note:
    """Append a validated note to a project."""

    if not isinstance(body, str) or not body.strip():
        raise ValueError("Note body required")

    if len(body.encode("utf-8")) > 4096:
        raise ValueError("Note exceeds 4096 bytes")

    note = Note(
        uuid4().hex,
        body,
        _now(),
    )

    db.execute(
        "INSERT INTO memory_entries "
        "(project_id, entry_id, body, created_at) "
        "VALUES (?, ?, ?, ?)",
        (project_id, *note),
    )

    return note


def get_note(
    db: Connection,
    project_id: str,
    entry_id: str,
) -> Note | None:
    """Retrieve a note within a specific project."""

    row = db.execute(
        "SELECT entry_id, body, created_at "
        "FROM memory_entries "
        "WHERE project_id = ? AND entry_id = ?",
        (project_id, entry_id),
    ).fetchone()

    return Note(*row) if row else None


def recent_notes(
    db: Connection,
    project_id: str,
    limit: int = 20,
) -> list[Note]:
    """Return recent notes using a bounded result size."""

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError(
            "Limit must be an integer from 1 to 100"
        )

    rows = db.execute(
        "SELECT entry_id, body, created_at "
        "FROM memory_entries "
        "WHERE project_id = ? "
        "ORDER BY created_at DESC, entry_id DESC "
        "LIMIT ?",
        (project_id, limit),
    )

    return [Note(*row) for row in rows]
