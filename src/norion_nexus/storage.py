"""Local SQLite storage for Linux."""

import os
import sqlite3
import stat
from contextlib import closing, contextmanager
from pathlib import Path

from norion_nexus.migrations import initialize


def database_path() -> Path:
    """Prepare and validate private persistent storage."""

    base = Path(os.getenv("XDG_DATA_HOME", ""))

    if not base.is_absolute():
        base = Path.home() / ".local" / "share"

    folder = base / "norion-nexus"
    runtime = os.getenv("XDG_RUNTIME_DIR")

    if folder.resolve() != folder or (
        runtime and folder.is_relative_to(Path(runtime).resolve())
    ):
        raise PermissionError("Unsafe storage path")

    for parent in (folder, *folder.parents):
        if (parent / ".git").exists():
            raise PermissionError("Storage inside a repository")

    for parent in reversed(folder.parents):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            parent.mkdir(mode=0o700, exist_ok=True)
            info = parent.lstat()

        sticky = info.st_uid == 0 and info.st_mode & stat.S_ISVTX

        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid not in (0, os.getuid())
            or (info.st_mode & 0o022 and not sticky)
        ):
            raise PermissionError("Unsafe parent directory")

    folder.mkdir(
        mode=0o700,
        exist_ok=True,
    )

    info = folder.lstat()

    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise PermissionError("Unsafe storage directory")

    path = folder / "memory.sqlite3"

    try:
        fd = os.open(
            path,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o600,
        )
    except FileExistsError:
        pass
    else:
        os.close(fd)

    for file in (path, *folder.glob("memory.sqlite3-*")):
        info = file.lstat()

        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
        ):
            raise PermissionError("Unsafe database file")

    return path


@contextmanager
def open_database():
    """Open a validated SQLite database and close it on exit."""

    uri = database_path().as_uri() + "?mode=rw"

    with closing(
        sqlite3.connect(
            uri,
            uri=True,
            isolation_level=None,
        )
    ) as db:
        initialize(db)
        yield db
