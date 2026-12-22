---
name: render
description: "Use to preview Mermaid diagrams in Markdown or .mmd files, render them to PNG, or check for errors and readability."
---

Resolve [the renderer](../../scripts/render.mjs) relative to this installed `SKILL.md`. Keep the working directory unchanged so input paths resolve from the user's project.

Run `node "<absolute path to render.mjs>" "<input file>"`. Append a quoted output folder only if requested. The renderer replaces numbered PNGs there. Otherwise it uses temporary storage.

Inspect each printed PNG if the client can open images. Report any parse errors, unreadable labels or lines that obscure the diagram. If you cannot inspect the images, share their paths and say which checks remain. If rendering fails, report the error. Rendering needs Node.js, a Chromium-based browser and network access for the first download of each Mermaid version.
