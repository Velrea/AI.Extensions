# AI.Extensions

Use these plugins in Codex or Claude Code to manage project work, hand off a task, preview diagrams, coordinate sessions or explore an idea.

## Install

Add the marketplace once, then install the plugins you want. These examples install Project. Replace `project` with any plugin name below.

### Codex

```bash
codex plugin marketplace add Velrea/AI.Extensions
codex plugin add project@ai-extensions
```

If you already added the marketplace, refresh it with `codex plugin marketplace upgrade ai-extensions` before installing. In a new chat, try `$project:work` and ask what is ready.

### Claude Code

```bash
claude plugin marketplace add Velrea/AI.Extensions
claude plugin install project@ai-extensions
```

In a new chat, try `/project:work` and ask what is ready.

## Plugins

- [project](plugins/project/) captures ideas, tracks work, records decisions and keeps repository documentation current.
- [general](plugins/general/) writes a one-time handoff and resumes work from it.
- [mermaid](plugins/mermaid/) renders diagrams for review before you publish them. It needs Node.js and a Chromium-based browser.
- [sessions](plugins/sessions/) lets you coordinate independent assignments across chats or take one change through review and delivery in a single chat.
- [workshop](plugins/workshop/) helps you explore an idea, clarify what you want and choose between options.

See [skills and client compatibility](docs/marketplace.md) for the full list.

## License

MIT. See [LICENSE.md](LICENSE.md).
