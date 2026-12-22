"""Check both marketplaces against the plugins they distribute."""

import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ROOT / "plugins"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Marketplace(unittest.TestCase):
    def test_both_clients_offer_each_plugin_from_the_same_directory(self):
        codex = read(ROOT / ".agents/plugins/marketplace.json")
        claude = read(ROOT / ".claude-plugin/marketplace.json")
        names = {path.name for path in PLUGINS.iterdir() if path.is_dir()}
        for catalog in (codex, claude):
            self.assertEqual(catalog["name"], "ai-extensions")
            self.assertCountEqual([entry["name"] for entry in catalog["plugins"]], names)
        for entry in claude["plugins"]:
            self.assertEqual(entry, {"name": entry["name"], "source": f"./plugins/{entry['name']}"})
        for entry in codex["plugins"]:
            self.assertEqual(entry["source"], {"source": "local", "path": f"./plugins/{entry['name']}"})
            self.assertEqual(entry["policy"]["installation"], "AVAILABLE")

    def test_native_manifests_match_and_ship_skills(self):
        for plugin in PLUGINS.iterdir():
            if not plugin.is_dir():
                continue
            with self.subTest(plugin=plugin.name):
                if (plugin / "hooks").is_dir():
                    # Codex loads no plugin hooks when a root plugin.json exists.
                    self.assertFalse((plugin / "plugin.json").exists())
                    manifest = read(plugin / ".codex-plugin/plugin.json")
                else:
                    manifest = read(plugin / "plugin.json")
                    self.assertEqual(manifest.pop("$schema"), "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
                self.assertEqual(manifest, read(plugin / ".claude-plugin/plugin.json"))
                self.assertEqual(manifest["name"], plugin.name)
                self.assertTrue(list(plugin.glob("skills/*/SKILL.md")))
