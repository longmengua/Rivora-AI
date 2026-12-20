"""Desktop authentication and package entrypoint checks, without GPU/network."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from local_ai.agent import Agent
from local_ai.main import create_app


class DesktopEntryPoints(unittest.IsolatedAsyncioTestCase):
    async def test_only_upstream_chat_and_native_permission(self):
        with tempfile.TemporaryDirectory() as temp:
            env = {
                "LOCAL_AI_DESKTOP_ACCESS": "fixture-pipe-secret",
                "LOCAL_AI_DESKTOP_HOST": "fixture-native-secret",
                "LOCAL_AI_WORKSPACE": temp,
                "LOCAL_AI_DESKTOP_STATE": str(Path(temp) / "state"),
                "LOCAL_AI_OLLAMA_PORT": "1",
            }
            agents = []

            def agent_factory(*args):
                agent = Agent(*args)
                agents.append(agent)
                return agent

            with patch.dict(os.environ, env), patch("local_ai.desktop_api.Agent", side_effect=agent_factory):
                try:
                    app = create_app(provider=object())
                    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 12345))
                    session = uuid4()
                    permission = f"/api/local-ai/desktop/{session}/permission"
                    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
                        self.assertEqual((await client.get("/agent")).status_code, 404)
                        self.assertEqual((await client.get("/agent/agent.js")).status_code, 404)
                        self.assertEqual((await client.post("/api/v1/chat", json={})).status_code, 403)
                        self.assertEqual((await client.post(permission, json={"full": True})).status_code, 403)
                        pipe = {"Authorization": "Bearer fixture-pipe-secret"}
                        native = {"Authorization": "Bearer fixture-native-secret"}
                        self.assertEqual((await client.post(permission, json={"full": True}, headers=pipe)).status_code, 403)
                        self.assertEqual((await client.post(permission, json={"full": True}, headers=native)).json(), {"full": True})
                        self.assertEqual((await client.post(permission, json={"full": False}, headers=native)).json(), {"full": False})
                finally:
                    for agent in agents:
                        agent.journal.db.close()

    def test_surface_resource_and_legacy_storage(self):
        root = Path(__file__).resolve().parents[2]
        self.assertTrue((root / "src/local_ai/resources/windows_surface.ps1").is_file())
        self.assertTrue((root / "desktop/Infrastructure/Storage/AgentTurnEvidence.cs").is_file())
        self.assertFalse((root / "src/local_ai/desktop_web/index.html").exists())
        self.assertFalse((root / "desktop/Infrastructure/Codex/AgentClient.cs").exists())


if __name__ == "__main__":
    unittest.main()
