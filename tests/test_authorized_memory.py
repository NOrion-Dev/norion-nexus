"""Synthetic notes in a disposable database, with no MCP listener."""

import os
import tempfile
import unittest
from unittest.mock import patch

from norion_nexus.authorized_memory import AuthorizedMemory
from norion_nexus.config import settings
from norion_nexus.memory import create_project
from norion_nexus.security.agent_verifier import AgentVerifier
from norion_nexus.security.project_access import Grant, Operation, ProjectPolicy
from norion_nexus.storage import open_database


class TestAuthorizedMemory(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory(dir="/tmp"))
        self.enterContext(patch.dict(os.environ, {
            "XDG_DATA_HOME": root,
            "XDG_RUNTIME_DIR": "",
            "NEXUS_TUNNEL_HOST": "",
        }))
        with open_database() as db:
            self.a = create_project(db, "A")
            self.b = create_project(db, "B")
        self.auth = AgentVerifier(("writer", "reader"), settings.resource_url)
        self.addCleanup(self.auth.revoke_all)
        self.writer = self.auth.issue_token("writer")
        self.reader = self.auth.issue_token("reader")
        self.service = AuthorizedMemory(self.auth, ProjectPolicy((
            Grant("writer", self.a, Operation.APPEND),
            Grant("reader", self.a, Operation.READ),
        )))

    async def write(self):
        return await self.service.add_note(
            token=self.writer, project_id=self.a, body="Synthetic decision"
        )

    async def read(self, token, project=None):
        return await self.service.recent_notes(
            token=token, project_id=self.a if project is None else project
        )

    async def test_shared_note_across_connections(self):
        note = await self.write()
        recovered = await self.service.get_note(
            token=self.reader, project_id=self.a, entry_id=note.entry_id
        )
        self.assertEqual(recovered, note)
        self.assertEqual(await self.read(self.reader), [note])

    async def test_reader_cannot_write(self):
        with self.assertRaises(PermissionError):
            await self.service.add_note(
                token=self.reader, project_id=self.a, body="Denied"
            )
        self.assertEqual(await self.read(self.reader), [])

    async def test_writer_cannot_read(self):
        note = await self.write()
        with self.assertRaises(PermissionError):
            await self.read(self.writer)
        with self.assertRaises(PermissionError):
            await self.service.get_note(
                token=self.writer, project_id=self.a, entry_id=note.entry_id
            )

    async def test_denials_before_storage(self):
        with patch("norion_nexus.authorized_memory.open_database") as opened:
            for project in (self.b, "unknown"):
                with self.assertRaises(PermissionError):
                    await self.read(self.reader, project)
                with self.assertRaises(PermissionError):
                    await self.service.get_note(
                        token=self.reader, project_id=project, entry_id="unknown"
                    )
                with self.assertRaises(PermissionError):
                    await self.service.add_note(
                        token=self.writer, project_id=project, body=""
                    )
            opened.assert_not_called()

    async def test_entry_stays_in_project(self):
        note = await self.write()
        self.service.replace_policy(ProjectPolicy((
            Grant("reader", self.b, Operation.READ),
        )))
        self.assertIsNone(await self.service.get_note(
            token=self.reader, project_id=self.b, entry_id=note.entry_id
        ))

    async def test_policy_change(self):
        await self.write()
        self.service.replace_policy(ProjectPolicy())
        with self.assertRaises(PermissionError):
            await self.write()
        with self.assertRaises(PermissionError):
            await self.read(self.reader)

    async def test_invalid_credential(self):
        with patch("norion_nexus.authorized_memory.open_database") as opened:
            with self.assertRaises(PermissionError):
                await self.read("reader")
            opened.assert_not_called()

    async def test_revocation(self):
        await self.write()
        self.auth.revoke_token("writer")
        with self.assertRaises(PermissionError):
            await self.write()
        self.assertEqual(len(await self.read(self.reader)), 1)

    async def test_rotation(self):
        replacement = self.auth.issue_token("reader")
        with self.assertRaises(PermissionError):
            await self.read(self.reader)
        self.assertEqual(await self.read(replacement), [])

    async def test_expiration(self):
        access = await self.auth.verify_token(self.reader)
        with patch("norion_nexus.security.token_verifier.time") as clock:
            clock.time.return_value = access.expires_at
            with self.assertRaises(PermissionError):
                await self.read(self.reader)

    async def test_content_limits(self):
        with self.assertRaises(ValueError):
            await self.service.add_note(
                token=self.writer, project_id=self.a, body="x" * 4097
            )
        self.assertEqual(await self.read(self.reader), [])

    async def test_page_limit(self):
        with self.assertRaises(ValueError):
            await self.service.recent_notes(
                token=self.reader, project_id=self.a, limit=101
            )
