"""Build the Agent Plugins 1.1 release archive from the shared Sessions sources."""

import json
from pathlib import Path
import sys
import zipfile

SOURCE = Path(__file__).resolve().parents[1] / "plugins/sessions"
SCHEMA = "https://agent-plugins.org/schemas/1.1.0/"


def package(output):
    manifest = json.loads((SOURCE / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    manifest = {"$schema": SCHEMA + "plugin.schema.json", **manifest}
    with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
        archive.write(SOURCE.parents[1] / "LICENSE.md", "LICENSE.md")
        archive.writestr("plugin.json", json.dumps(manifest, indent=2))
        for name in ("skills/orchestrator/SKILL.md", "skills/worker/SKILL.md", "references/shared-rules.md"):
            archive.write(SOURCE / name, name)


if __name__ == "__main__":
    package(sys.argv[1])
