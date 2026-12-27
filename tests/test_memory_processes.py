"""Verify authorized SQLite handoff across two sequential Python processes."""

import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

from norion_nexus.authorized_memory import AuthorizedMemory
from norion_nexus.config import settings
from norion_nexus.memory import create_project
from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.security.project_access import Grant, Operation, ProjectPolicy
from norion_nexus.storage import open_database


async def worker(role, data):
    """Provision an independent verifier in each trusted test process."""
    check = unittest.TestCase()
    auth = AgentVerifier((role,), settings.resource_url)
    token = auth.issue_token(role)
    try:
        if role == "writer":
            with open_database() as db:
                project = create_project(db, "Synthetic A")
                other = create_project(db, "Synthetic B")
            policy = ProjectPolicy((Grant(role, project, Operation.APPEND),))
            service = AuthorizedMemory(auth, policy)
            note = await service.add_note(
                token=token, project_id=project, body=data["body"]
            )
            with check.assertRaises(PermissionError):
                await service.recent_notes(token=token, project_id=project)
            return {"project": project, "other": other, "entry": note.entry_id}

        check.assertEqual(role, "reader")
        project = data["project"]
        policy = ProjectPolicy((Grant(role, project, Operation.READ),))
        service = AuthorizedMemory(auth, policy)
        note = await service.get_note(
            token=token, project_id=project, entry_id=data["entry"]
        )
        check.assertIsNotNone(note)
        with check.assertRaises(PermissionError):
            await service.get_note(
                token=token, project_id=data["other"], entry_id=data["entry"]
            )
        with check.assertRaises(PermissionError):
            await service.add_note(
                token=token, project_id=project, body="Denied write"
            )
        notes = await service.recent_notes(token=token, project_id=project)
        check.assertEqual(notes, [note])
        return {"body": note.body, "entry": note.entry_id}
    finally:
        auth.revoke_all()


class TestMemoryProcesses(unittest.TestCase):
    def test_authorized_handoff_after_writer_exit(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as root:
            env = os.environ.copy()
            env.pop("NEXUS_MCP_TOKEN", None)
            env.update(XDG_DATA_HOME=root, XDG_RUNTIME_DIR="", NEXUS_TUNNEL_HOST="")

            def run_worker(role, data):
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve()), role],
                    input=json.dumps(data), text=True, env=env,
                    capture_output=True, timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            body = "Synthetic decision " + uuid4().hex
            ids = run_worker("writer", {"body": body})
            self.assertEqual(set(ids), {"project", "other", "entry"})
            self.assertNotEqual(ids["project"], ids["other"])
            db = Path(root) / "norion-nexus" / "memory.sqlite3"
            self.assertTrue(db.is_file())
            self.assertEqual(db.stat().st_mode & 0o777, 0o600)
            recovered = run_worker("reader", ids)
            self.assertEqual(recovered, {"body": body, "entry": ids["entry"]})
        self.assertFalse(Path(root).exists())


if __name__ == "__main__":
    if sys.argv[1:] in (["writer"], ["reader"]):
        print(json.dumps(asyncio.run(worker(sys.argv[1], json.load(sys.stdin)))))
    else:
        unittest.main()
