"""Regression tests for SQLite schema initialization."""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from norion_nexus.migrations import initialize


class TestMigrations(unittest.TestCase):

    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = Path(folder) / "test.sqlite3"
        self.db = self.connect()

    def connect(self):
        db = sqlite3.connect(
            self.path,
            isolation_level=None,
        )
        self.addCleanup(db.close)
        return db

    def test_reopen(self):
        db = self.db
        initialize(db)

        db.execute(
            "INSERT INTO projects VALUES "
            "('p', 'Demo', '2026-12-26T00:00:00Z')"
        )

        db.execute(
            "INSERT INTO memory_entries (project_id, entry_id, body, created_at) VALUES "
            "('p','e','Note','2026-12-26T00:00:00Z')"
        )

        db.close()

        db = self.connect()
        initialize(db)

        self.assertEqual(
            db.execute("PRAGMA user_version").fetchone(),
            (2,),
        )

        self.assertEqual(
            db.execute("PRAGMA foreign_keys").fetchone(),
            (1,),
        )

        rows = db.execute(
            "SELECT body FROM memory_entries "
            "WHERE project_id = ?",
            ("p",),
        )

        self.assertEqual(rows.fetchall(), [("Note",)])

    def test_orphan(self):
        initialize(self.db)

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO memory_entries (project_id, entry_id, body, created_at) VALUES "
                "('p','e','Note','t')"
            )

    def test_body_limits(self):
        initialize(self.db)

        self.db.execute(
            "INSERT INTO projects VALUES ('p','Demo','t')"
        )

        sql = (
            "INSERT INTO memory_entries (project_id, entry_id, body, created_at) VALUES "
            "('p','e',?,'t')"
        )

        for body in ("", "   ", "á" * 2049):
            with self.subTest(size=len(body)):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(sql, (body,))

        self.db.execute(sql, ("á" * 2048,))

    def test_future_version(self):
        self.db.execute("PRAGMA user_version = 99")

        with self.assertRaisesRegex(
            RuntimeError, "Unsupported"
        ):
            initialize(self.db)

        self.assertEqual(
            self.db.execute("PRAGMA user_version").fetchone(),
            (99,),
        )

    def test_unknown_database(self):
        self.db.execute(
            "CREATE TABLE existing (id INTEGER)"
        )

        with self.assertRaisesRegex(
            RuntimeError, "Unrecognized"
        ):
            initialize(self.db)

        self.assertEqual(
            self.db.execute(
                "SELECT name FROM sqlite_schema"
            ).fetchall(),
            [("existing",)],
        )

    def test_rollback(self):
        def deny_index(action, name, *args):
            if (
                action == sqlite3.SQLITE_CREATE_INDEX
                and name == "recent_entries"
            ):
                return sqlite3.SQLITE_DENY

            return sqlite3.SQLITE_OK

        self.db.set_authorizer(deny_index)

        with self.assertRaises(sqlite3.DatabaseError):
            initialize(self.db)

        self.db.set_authorizer(None)

        self.assertFalse(self.db.in_transaction)

        self.assertEqual(
            self.db.execute("PRAGMA user_version").fetchone(),
            (0,),
        )

        self.assertEqual(
            self.db.execute(
                "SELECT name FROM sqlite_schema"
            ).fetchall(),
            [],
        )

        initialize(self.db)


if __name__ == "__main__":
    unittest.main()
