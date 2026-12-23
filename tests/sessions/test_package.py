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
SKILLS = {"skills/orchestrator/SKILL.md", "skills/worker/SKILL.md"}
OPT_IN = ("Autonomous merging: allowed when a Sessions orchestrator clears the pull request. "
          "Otherwise, merge only on the user's go.")


class Packaging(unittest.TestCase):
    def test_native_packages_contain_only_manifests_readme_skills_and_hooks(self):
        files = {p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file()}
        self.assertEqual(files, SKILLS | {".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "README.md",
                                         "hooks/hooks.json", "scripts/queue_hook.py"})
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest, claude)
        self.assertEqual(manifest["name"], "sessions")
        self.assertNotIn("hooks", manifest)
        self.assertNotIn("extensions", manifest)

    def test_skills_and_docs_give_the_same_opt_in_line(self):
        for path in [PLUGIN / skill for skill in sorted(SKILLS)] + [ROOT / "docs/sessions.md"]:
            with self.subTest(path=path.name):
                self.assertIn(OPT_IN, path.read_text(encoding="utf-8"))

    def test_portable_release_contains_both_original_skills(self):
        with tempfile.TemporaryDirectory(prefix="sessions release ") as tmp:
            archive = Path(tmp) / "sessions.zip"
            subprocess.run([sys.executable, str(ROOT / "scripts/package_sessions.py"), str(archive)],
                           cwd=tmp, check=True, timeout=10)
            with zipfile.ZipFile(archive) as package:
                self.assertCountEqual(package.namelist(), SKILLS | {"plugin.json", "LICENSE.md"})
                for skill in SKILLS:
                    self.assertEqual(package.read(skill), (PLUGIN / skill).read_bytes())
                manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
                manifest["$schema"] = "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json"
                self.assertEqual(json.loads(package.read("plugin.json")), manifest)


if __name__ == "__main__":
    unittest.main()
