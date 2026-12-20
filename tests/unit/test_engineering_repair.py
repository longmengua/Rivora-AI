"""Real filesystem and local Git tests; no model, Windows, network or pytest required."""
import asyncio
import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from local_ai.agent import Agent
from local_ai.events import Journal
from local_ai.providers import LocalProvider
from local_ai.tools import (
    Create,
    GitOperation,
    PathArgs,
    Replace,
    Transfer,
    WorkspaceTools,
)


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)
    return result.stdout.strip()


class EngineeringGitTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name).resolve()
        self.repo = self.workspace / "app"
        git(self.workspace, "init", "--bare", "--initial-branch=main", "remote.git")
        git(self.workspace, "init", "--initial-branch=main", "app")
        git(self.repo, "config", "user.name", "Fixture")
        git(self.repo, "config", "user.email", "fixture@example.test")
        git(self.repo, "config", "commit.gpgSign", "false")
        git(self.repo, "config", "core.autocrlf", "false")
        for name in ("current.txt", "prior.txt", "delete.txt", "move.txt"):
            (self.repo / name).write_bytes(b"old\n")
        (self.repo / ".gitignore").write_text("ignored.txt\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "initial")
        git(self.repo, "remote", "add", "origin", str(self.workspace / "remote.git"))
        git(self.repo, "push", "origin", "main")
        self.tools = WorkspaceTools(self.workspace, Journal(self.workspace / "state/db.sqlite"),
                                    "fixture", self.workspace / "state")
        self.addCleanup(self.tools.journal.db.close)

    async def operation(self, action, **kwargs):
        return await self.tools.run_git(GitOperation(path="app", action=action, **kwargs), False)

    async def replace(self, file, value):
        path = self.repo / file
        data = path.read_bytes()
        return await self.tools.replace(Replace(
            path=f"app/{file}", sha256=hashlib.sha256(data).hexdigest(),
            old=data.decode(), new=value), False)

    async def test_real_write_commit_push_and_pull(self):
        (self.repo / "prior.txt").write_text("user work")
        self.assertTrue((await self.replace("current.txt", "new\n"))["verified"])
        self.assertTrue((await self.tools.create(Create(path="app/created.txt", text="created"), False))["verified"])
        self.assertTrue((await self.tools.remove(PathArgs(path="app/delete.txt"), False))["verified"])
        self.assertTrue((await self.tools.move(Transfer(path="app/move.txt", destination="app/moved.txt"), False))["verified"])
        # Follow-up requests keep verified session edits, but do not inherit push permission.
        self.tools.bind("commit the changes")
        with self.assertRaises(PermissionError):
            await self.operation("add", paths=["prior.txt"])
        expected = ["current.txt", "created.txt", "delete.txt", "move.txt", "moved.txt"]
        receipt = await self.operation("commit", paths=expected, message="verified edit")
        self.assertTrue(receipt["verified"], receipt)
        self.assertEqual(set(receipt["paths"]), set(expected))
        self.assertEqual((self.repo / "prior.txt").read_text(), "user work")
        with self.assertRaises(PermissionError):
            await self.operation("push", branch="main")
        # This is the server-side authorization state; not a model/permission UI test.
        self.tools.git_push = True
        pushed = await self.operation("push", branch="main")
        self.assertTrue(pushed["verified"], pushed)
        self.assertEqual(git(self.workspace / "remote.git", "rev-parse", "main"), receipt["commit"])
        git(self.workspace, "-c", "core.autocrlf=false", "clone", str(self.workspace / "remote.git"), "readback")
        self.assertEqual((self.workspace / "readback/current.txt").read_bytes(), b"new\n")
        self.assertFalse((self.workspace / "readback/delete.txt").exists())
        self.assertEqual((self.workspace / "readback/prior.txt").read_bytes(), b"old\n")

    async def test_preexisting_changes_never_become_eligible(self):
        (self.repo / "prior.txt").write_text("user work")
        self.assertTrue((await self.replace("prior.txt", "edited"))["verified"])
        with self.assertRaises(PermissionError):
            await self.operation("commit", paths=["prior.txt"], message="must not commit")

    async def test_external_changes_and_staged_user_changes_are_rejected(self):
        await self.replace("current.txt", "agent")
        (self.repo / "current.txt").write_text("external write")
        with self.assertRaises(PermissionError):
            await self.operation("add", paths=["current.txt"])
        await self.replace("delete.txt", "agent")
        (self.repo / "prior.txt").write_text("user staged")
        git(self.repo, "add", "prior.txt")
        with self.assertRaises(PermissionError):
            await self.operation("commit", paths=["delete.txt"], message="must not commit")
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "prior.txt")

    async def test_restore_and_ignored_file(self):
        await self.tools.remove(PathArgs(path="app/delete.txt"), False)
        self.assertTrue((await self.tools.restore(PathArgs(path="app/delete.txt"), False))["verified"])
        self.assertEqual((self.repo / "delete.txt").read_bytes(), b"old\n")
        self.assertTrue((await self.tools.create(Create(path="app/ignored.txt", text="ignore"), False))["verified"])
        self.assertTrue((await self.tools.create(Create(path="app/allowed.txt", text="allowed"), False))["verified"])
        with self.assertRaises(PermissionError):
            await self.operation("add", paths=["allowed.txt", "ignored.txt"])
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "")

    async def test_agent_executor_permission_and_verified_commit(self):
        agent = Agent(self.workspace / "agent-state", self.workspace, LocalProvider(1))
        self.addCleanup(agent.journal.db.close)
        session = agent.session("test-session")
        events = []
        def emit(kind, **fields):
            events.append((kind, fields))

        async def run(call, tool, args):
            return await agent.execute(session, "test-task", call, session.tools.registry[tool], args, emit)

        created = await run("create", "create_file", {"path": "app/executor.txt", "text": "verified"})
        self.assertTrue(created["ok"])
        operation = {"path": "app", "action": "commit", "paths": ["executor.txt"], "message": "executor test"}
        before = git(self.repo, "rev-parse", "HEAD")
        pending = asyncio.create_task(run("deny", "git", operation))
        try:
            for _ in range(100):
                if ("test-task", "deny") in agent.approvals:
                    break
                await asyncio.sleep(.01)
            agent.approvals[("test-task", "deny")].set_result(False)
            denied = await pending
            self.assertTrue(denied["denied"])
            self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)
        finally:
            if not pending.done():
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
        session.full = True
        events.clear()
        result = await run("allow", "git", operation)
        self.assertTrue(result["ok"], result)
        self.assertEqual(sum(kind == "approval" for kind, _ in events), 0)
        self.assertNotEqual(git(self.repo, "rev-parse", "HEAD"), before)

    @unittest.skipIf(os.name == "nt", "POSIX shell hook fixture; Windows hooks covered by Git for Windows")
    async def test_repository_hook_is_not_bypassed(self):
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 7\n")
        hook.chmod(0o755)
        await self.replace("current.txt", "agent")
        before = git(self.repo, "rev-parse", "HEAD")
        result = await self.operation("commit", paths=["current.txt"], message="hook blocks")
        self.assertFalse(result["verified"])
        self.assertNotEqual(result["exit_code"], 0)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)


if __name__ == "__main__":
    unittest.main()