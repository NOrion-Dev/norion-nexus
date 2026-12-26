"""Project memory persistence and isolation tests."""

import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from norion_nexus.memory import (
    add_note,
    create_project,
    get_note,
    recent_notes,
)
from norion_nexus.storage import open_database


class TestMemory(unittest.TestCase):

    def setUp(self):
        root = self.enterContext(TemporaryDirectory())

        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "XDG_DATA_HOME": root,
                    "XDG_RUNTIME_DIR": "",
                },
            )
        )

        with open_database() as db:
            self.a = create_project(db, "Project A")
            self.b = create_project(db, "Project B")

    def test_reopen(self):
        with open_database() as db:
            note = add_note(
                db,
                self.a,
                "Use SQLite for project 'Demo'.",
            )

        with open_database() as db:
            self.assertEqual(
                get_note(db, self.a, note.entry_id),
                note,
            )

    def test_isolation(self):
        with open_database() as db:
            note = add_note(db, self.a, "Private A")

            self.assertIsNone(
                get_note(db, self.b, note.entry_id)
            )

            self.assertEqual(
                recent_notes(db, self.b),
                [],
            )

    def test_blank(self):
        with open_database() as db:
            with self.assertRaises(ValueError):
                create_project(db, "   ")

            with self.assertRaises(ValueError):
                add_note(db, self.a, "\t\n")

    def test_bytes(self):
        with open_database() as db:
            add_note(db, self.a, "á" * 2048)

            with self.assertRaises(ValueError):
                add_note(db, self.a, "á" * 2049)

            self.assertEqual(
                len(recent_notes(db, self.a)),
                1,
            )

    def test_order(self):
        with open_database() as db, patch(
            "norion_nexus.memory._now",
            side_effect=[
                "2026-12-26T12:00:00+00:00",
                "2026-12-26T13:00:00+00:00",
            ],
        ):
            add_note(db, self.a, "First")

            last = add_note(db, self.a, "Second")

            self.assertEqual(
                recent_notes(db, self.a, 1),
                [last],
            )

    def test_limits(self):
        with open_database() as db:
            for limit in (0, -1, 101, True, 1.5):
                with self.subTest(limit=limit):
                    with self.assertRaises(ValueError):
                        recent_notes(db, self.a, limit)


if __name__ == "__main__":
    unittest.main()
