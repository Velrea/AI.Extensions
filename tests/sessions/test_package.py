"""Validate the two native manifests and the portable Sessions distribution."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/sessions"
INSTRUCTIONS = {"skills/orchestrator/SKILL.md", "skills/worker/SKILL.md", "references/shared-rules.md"}


class Packaging(unittest.TestCase):
    def test_native_packages_contain_only_manifests_readme_instructions_and_hooks(self):
        files = {p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file()}
        self.assertEqual(files, INSTRUCTIONS | {".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "README.md",
                                         "hooks/hooks.json", "scripts/queue_hook.py"})
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest, claude)
        self.assertEqual(manifest["name"], "sessions")
        self.assertNotIn("hooks", manifest)
        self.assertNotIn("extensions", manifest)

    def test_portable_release_contains_the_original_instructions(self):
        with tempfile.TemporaryDirectory(prefix="sessions release ") as tmp:
            archive = Path(tmp) / "sessions.zip"
            subprocess.run([sys.executable, str(ROOT / "scripts/package_sessions.py"), str(archive)],
                           cwd=tmp, check=True, timeout=10)
            with zipfile.ZipFile(archive) as package:
                self.assertCountEqual(package.namelist(), INSTRUCTIONS | {"plugin.json", "LICENSE.md"})
                for name in INSTRUCTIONS:
                    self.assertEqual(package.read(name), (PLUGIN / name).read_bytes())
                manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
                manifest["$schema"] = "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json"
                self.assertEqual(json.loads(package.read("plugin.json")), manifest)


if __name__ == "__main__":
    unittest.main()
