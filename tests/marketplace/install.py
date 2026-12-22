"""Exercise real marketplace installs in temporary client profiles."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = {
    "project": ["work", "idea", "decide", "document", "groom"],
    "general": ["handoff"],
    "mermaid": ["render"],
    "sessions": ["orchestrator", "worker"],
    "workshop": ["converge", "interview", "riff"],
}


def codex_skills(**options):
    # Keep stdin open until the app server answers the discovery request.
    with subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, **options) as server:
        timeout = threading.Timer(30, server.kill)
        timeout.start()
        try:
            def send(**message):
                print(json.dumps(message), file=server.stdin, flush=True)

            def receive(request_id):
                for line in server.stdout:
                    message = json.loads(line)
                    if message.get("id") == request_id:
                        if "error" in message:
                            raise RuntimeError(message["error"])
                        return message["result"]
                raise RuntimeError("Codex exited before answering")

            send(id=1, method="initialize", params={"clientInfo": {"name": "marketplace-test", "version": "1"}})
            receive(1)
            send(method="initialized", params={})
            send(id=2, method="skills/list", params={"cwds": [options["cwd"]]})
            return receive(2)["data"][0]
        finally:
            server.terminate()
            timeout.cancel()


class Install(unittest.TestCase):
    def test_marketplaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "codex").mkdir()
            (home / "claude").mkdir()
            env = dict(os.environ, CODEX_HOME=str(home / "codex"), CLAUDE_CONFIG_DIR=str(home / "claude"),
                       CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
            options = dict(env=env, cwd=tmp, stdout=subprocess.PIPE, encoding="utf-8")

            def run(*args):
                return subprocess.run(args, **options, timeout=60, check=True).stdout

            for client in ("codex", "claude"):
                run(client, "plugin", "marketplace", "add", str(ROOT))
            for name in SKILLS:
                plugin = name + "@ai-extensions"
                run("codex", "plugin", "add", plugin)
                run("claude", "plugin", "install", plugin)

            inventory = codex_skills(**options)
            self.assertFalse(inventory["errors"])
            installed = json.loads(run("claude", "plugin", "list", "--json"))
            for name, skills in SKILLS.items():
                with self.subTest(plugin=name):
                    plugin = name + "@ai-extensions"
                    expected = [f"{name}:{skill}" for skill in skills]
                    found = [s for s in inventory["skills"] if s.get("pluginId") == plugin and s["enabled"]]
                    self.assertCountEqual([s["name"] for s in found], expected)
                    for skill in found:
                        self.assertTrue(Path(skill["path"]).resolve().is_relative_to((home / "codex").resolve()))
                    entry, = [item for item in installed if item["id"] == plugin and item["enabled"]]
                    claude_root = Path(entry["installPath"]).resolve()
                    self.assertTrue(claude_root.is_relative_to((home / "claude").resolve()))
                    report = json.loads(run("claude", "plugin", "validate", "--json", str(claude_root)))
                    self.assertCountEqual(report["provides"]["skills"], expected)
                    if name == "mermaid":
                        renderer = Path("scripts/render.mjs")
                        original = (ROOT / "plugins/mermaid" / renderer).read_bytes()
                        codex_root = Path(found[0]["path"]).parents[2]
                        for root in (codex_root, claude_root):
                            self.assertEqual((root / renderer).read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
