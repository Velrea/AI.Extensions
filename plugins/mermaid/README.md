# mermaid

Mermaid diagrams that read cleanly where they're published.

As a diagram grows, lines can cross boxes and labels can shrink until nobody can read them. Preview each diagram as an image in Codex or Claude Code before you commit it.

- Renders with the same Mermaid release GitHub uses, or with Mermaid 12 and its new layout.
- Shows the error a reader would see when a diagram won't render.
- Requires Node.js and Edge, Chrome, or Chromium. The first render of each Mermaid version needs network access.

## Install

In Codex, run

```bash
codex plugin marketplace add Velrea/AI.Extensions
codex plugin add mermaid@ai-extensions
```

In Claude Code, run

```bash
claude plugin marketplace add Velrea/AI.Extensions
claude plugin install mermaid@ai-extensions
```

Replace `diagram.mmd` with your diagram or a Markdown file containing Mermaid blocks. Run `$mermaid:render diagram.mmd` in Codex or `/mermaid:render diagram.mmd` in Claude Code.
