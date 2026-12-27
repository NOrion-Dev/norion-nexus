"""Exercise the real initializer against disposable version 1 databases."""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from norion_nexus.migrations import _create_v1, initialize


class TestMigrationsV2(unittest.TestCase):
    def connect(self):
        db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(db.close)
        return db

    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "test.sqlite3"
        self.db = db = self.connect()
        _create_v1(db)
        db.execute("PRAGMA user_version = 1")
        for project in ("a", "b"):
            db.execute("INSERT INTO projects VALUES (?, ?, 't')", (project, project))
            db.execute(
                "INSERT INTO memory_entries VALUES (?, 'same', ?, 't')",
                (project, "Decisión " + project),
            )

    def snapshot(self, db):
        return (
            db.execute("PRAGMA user_version").fetchone(),
            db.execute("SELECT * FROM sqlite_schema ORDER BY name").fetchall(),
            db.execute("SELECT * FROM projects ORDER BY project_id").fetchall(),
            db.execute("SELECT * FROM memory_entries ORDER BY project_id").fetchall(),
        )

    def test_upgrade_preserves_legacy_notes(self):
        before = self.snapshot(self.db)
        initialize(self.db)
        self.db.close()
        db = self.connect()
        after = self.snapshot(db)
        self.assertEqual(after[0], (2,))
        self.assertEqual(after[2], before[2])
        self.assertEqual(after[3], [row + (None, None) for row in before[3]])
        self.assertEqual([r for r in after[1] if r[0] == "index"],
                         [r for r in before[1] if r[0] == "index"])
        self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])

    def test_second_initialization(self):
        initialize(self.db)
        before = self.snapshot(self.db)
        initialize(self.db)
        self.assertEqual(self.snapshot(self.db), before)

    def test_second_alter_failure_rolls_back(self):
        before = self.snapshot(self.db)
        changes = []

        def interrupt(action, *args):
            if action == sqlite3.SQLITE_ALTER_TABLE:
                changes.append(action)
                if len(changes) == 2:
                    return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        self.db.set_authorizer(interrupt)
        with self.assertRaises(sqlite3.DatabaseError):
            initialize(self.db)
        self.assertEqual(len(changes), 2)
        self.assertFalse(self.db.in_transaction)
        self.db.close()
        db = self.connect()
        self.assertEqual(self.snapshot(db), before)
        initialize(db)

    def test_unrecognized_v1(self):
        self.db.execute("DROP INDEX recent_entries")
        before = self.snapshot(self.db)
        with self.assertRaisesRegex(RuntimeError, "Unrecognized"):
            initialize(self.db)
        self.assertEqual(self.snapshot(self.db), before)

    def test_mislabeled_v2(self):
        self.db.execute("PRAGMA user_version = 2")
        before = self.snapshot(self.db)
        with self.assertRaisesRegex(RuntimeError, "Unrecognized"):
            initialize(self.db)
        self.assertEqual(self.snapshot(self.db), before)

    def test_orphan_rolls_back(self):
        self.db.execute("PRAGMA foreign_keys = OFF")
        self.db.execute("DELETE FROM projects WHERE project_id = 'a'")
        before = self.snapshot(self.db)
        with self.assertRaisesRegex(RuntimeError, "Foreign key"):
            initialize(self.db)
        self.assertEqual(self.snapshot(self.db), before)

    def test_partial_or_blank_metadata(self):
        initialize(self.db)
        for pair in (("writer", None), (None, "deadline"), (" ", "t"), ("w", " ")):
            with self.subTest(pair=pair), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(
                    "UPDATE memory_entries SET author_agent_id=?, expires_at=?", pair
                )

    def test_complete_metadata_round_trip(self):
        initialize(self.db)
        values = ("writer", "2027-02-01T00:00:00.000000+00:00")
        self.db.execute(
            "UPDATE memory_entries SET author_agent_id=?, expires_at=? "
            "WHERE project_id='a'", values
        )
        self.db.close()
        db = self.connect()
        initialize(db)
        self.assertEqual(db.execute(
            "SELECT author_agent_id, expires_at FROM memory_entries "
            "ORDER BY project_id"
        ).fetchall(), [values, (None, None)])
