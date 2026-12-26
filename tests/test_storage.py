"""Security and persistence tests for SQLite storage."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from norion_nexus.storage import database_path, open_database


class TestStorage(unittest.TestCase):

    def setUp(self):
        root = Path(
            self.enterContext(TemporaryDirectory())
        ).resolve()

        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "XDG_DATA_HOME": str(root / "data"),
                    "XDG_RUNTIME_DIR": str(root / "run"),
                    "HOME": str(root),
                },
            )
        )

    def test_persistence(self):
        with open_database() as db:
            db.execute(
                "INSERT INTO projects VALUES "
                "('p','Demo','2026-12-26T00:00:00Z')"
            )

        with open_database() as db:
            result = db.execute(
                "SELECT name FROM projects"
            ).fetchone()

            self.assertEqual(result, ("Demo",))

        path = database_path()

        self.assertEqual(
            path.stat().st_mode & 0o777,
            0o600,
        )

        self.assertEqual(
            path.parent.stat().st_mode & 0o777,
            0o700,
        )

    def test_directory(self):
        database_path().parent.chmod(0o755)

        self.assertRaises(
            PermissionError,
            database_path,
        )

    def test_file(self):
        database_path().chmod(0o644)

        self.assertRaises(
            PermissionError,
            database_path,
        )

    def test_symlink(self):
        path = database_path()
        path.unlink()
        path.symlink_to(path.parent / "missing")

        self.assertRaises(
            PermissionError,
            database_path,
        )

    def test_runtime(self):
        os.environ["XDG_DATA_HOME"] = (
            os.environ["XDG_RUNTIME_DIR"]
        )

        self.assertRaises(
            PermissionError,
            database_path,
        )

    def test_repository(self):
        (Path.home() / ".git").mkdir()

        self.assertRaises(
            PermissionError,
            database_path,
        )



    def test_private_parents(self):
        base = Path(os.environ["XDG_DATA_HOME"]) / "nested"

        os.environ["XDG_DATA_HOME"] = str(base)

        database_path()

        for directory in (base.parent, base):
            self.assertEqual(
                directory.stat().st_mode & 0o777,
                0o700,
            )

    def test_unsafe_parent(self):
        base = Path(os.environ["XDG_DATA_HOME"])

        base.mkdir()
        base.chmod(0o775)

        with self.assertRaisesRegex(
            PermissionError,
            "Unsafe parent directory",
        ):
            database_path()

        self.assertFalse(
            (base / "norion-nexus").exists()
        )


if __name__ == "__main__":
    unittest.main()
