"""Build the Agent Plugins 1.1 release archive from the shared Sessions sources."""

import json
from pathlib import Path
import sys
import zipfile

SOURCE = Path(__file__).resolve().parents[1] / "plugins/sessions"
SCHEMA = "https://agent-plugins.org/schemas/1.1.0/"


def package(output):
    manifest = json.loads((SOURCE / "plugin.json").read_text(encoding="utf-8"))
    manifest.pop("extensions", None)
    manifest["$schema"] = SCHEMA + "plugin.schema.json"
    handler = {"command": "python3", "args": ["-I", "${PLUGIN_ROOT}/scripts/follow_through.py", "portable"]}
    hooks = {name: [handler] for name in ("UserPromptSubmit", "PostToolUse", "Stop")}
    with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
        archive.write(SOURCE.parents[1] / "LICENSE.md", "LICENSE.md")
        archive.writestr("plugin.json", json.dumps(manifest, indent=2))
        archive.writestr("hooks.json", json.dumps({"$schema": SCHEMA + "hooks.schema.json", "hooks": hooks}, indent=2))
        for path in ("skills/orchestrator/SKILL.md", "scripts/follow_through.py"):
            archive.write(SOURCE / path, path)


if __name__ == "__main__":
    package(sys.argv[1])
