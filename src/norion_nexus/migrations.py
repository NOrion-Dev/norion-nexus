"""Versioned SQLite schema for project memory."""

import sqlite3
from contextlib import closing
from functools import lru_cache

VERSION = 2


def _create_v1(db: sqlite3.Connection) -> None:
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


def _upgrade_v1(db: sqlite3.Connection) -> None:
    """Keep historical notes intact. Never infer authors or deadlines."""
    db.execute("ALTER TABLE main.memory_entries ADD COLUMN author_agent_id TEXT")
    db.execute("""
        ALTER TABLE main.memory_entries ADD COLUMN expires_at TEXT
        CHECK (
            (author_agent_id IS NULL AND expires_at IS NULL)
            OR (
                author_agent_id IS NOT NULL
                AND length(trim(author_agent_id)) > 0
                AND expires_at IS NOT NULL
                AND length(trim(expires_at)) > 0
            )
        )
    """)


def _schema(db: sqlite3.Connection) -> tuple:
    return tuple(db.execute("""
        SELECT type, name, tbl_name, sql
        FROM main.sqlite_schema
        WHERE name NOT GLOB 'sqlite_*'
        ORDER BY type, name
    """))


@lru_cache(maxsize=2)
def _expected_schema(version: int) -> tuple:
    """Compare against DDL produced by this application and SQLite build."""
    with closing(sqlite3.connect(":memory:")) as reference:
        _create_v1(reference)
        if version == 2:
            _upgrade_v1(reference)
        return _schema(reference)


def initialize(db: sqlite3.Connection) -> None:
    """Initialize an empty store or upgrade a recognized v1 store atomically."""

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
            if db.execute("SELECT 1 FROM main.sqlite_schema LIMIT 1").fetchone():
                raise RuntimeError("Unrecognized database")
            _create_v1(db)
        elif version not in (1, VERSION):
            raise RuntimeError(f"Unsupported schema version: {version}")
        elif _schema(db) != _expected_schema(version):
            raise RuntimeError("Unrecognized database schema")

        if version < VERSION:
            _upgrade_v1(db)
            if _schema(db) != _expected_schema(VERSION):
                raise RuntimeError("Unexpected migration result")
            if db.execute("PRAGMA main.foreign_key_check").fetchone() is not None:
                raise RuntimeError("Foreign key violation")
            if db.execute("PRAGMA main.integrity_check").fetchall() != [("ok",)]:
                raise RuntimeError("Database integrity check failed")
            db.execute(f"PRAGMA main.user_version = {VERSION}")

        db.execute("COMMIT")

    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
