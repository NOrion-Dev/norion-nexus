"""Versioned SQLite schema for project memory."""

import sqlite3

VERSION = 1


def _create_schema(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE projects (
            project_id TEXT PRIMARY KEY,
            name TEXT NOT NULL CHECK (length(trim(name)) > 0),
            created_at TEXT NOT NULL
        ) STRICT
    """)

    db.execute("""
        CREATE TABLE memory_entries (
            project_id TEXT NOT NULL REFERENCES projects(project_id),
            entry_id TEXT NOT NULL,
            body TEXT NOT NULL CHECK (
                length(trim(body)) > 0 AND
                length(CAST(body AS BLOB)) <= 4096
            ),
            created_at TEXT NOT NULL,
            PRIMARY KEY (project_id, entry_id)
        ) STRICT
    """)

    db.execute("""
        CREATE INDEX recent_entries
        ON memory_entries(project_id, created_at DESC, entry_id DESC)
    """)


def initialize(db: sqlite3.Connection) -> None:
    """Configure a fresh connection and migrate an empty database."""

    if db.in_transaction:
        raise RuntimeError("Active transaction")

    db.execute("PRAGMA foreign_keys = ON")

    if db.execute("PRAGMA foreign_keys").fetchone() != (1,):
        raise RuntimeError("Foreign keys unavailable")

    db.execute("BEGIN IMMEDIATE")

    try:
        version = db.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version == 0:
            if db.execute(
                "SELECT 1 FROM sqlite_schema LIMIT 1"
            ).fetchone():
                raise RuntimeError("Unrecognized database")

            _create_schema(db)

            db.execute(f"PRAGMA user_version = {VERSION}")

        elif version != VERSION:
            raise RuntimeError(
                f"Unsupported schema version: {version}"
            )

        db.execute("COMMIT")

    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
