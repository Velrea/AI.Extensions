# Marketplace

After [installation](../README.md#install), select a skill by its full name. For example, use `$project:idea` in Codex or `/project:idea` in Claude Code. Use an explicit name when a task depends on a skill. Automatic selection varies by client and settings.

| Plugin | Skills in both clients | Client requirements |
| --- | --- | --- |
| [Project](../plugins/project/skills/) | `work`, `idea`, `decide`, `document`, `groom` | A large repository can be groomed one area at a time when delegation is unavailable. |
| [General](../plugins/general/skills/) | `handoff` | Writes under `.codex/handoffs/` in Codex or `.claude/handoffs/` in Claude Code. The client needs permission to write there and delete the handoff when resuming. |
| [Mermaid](../plugins/mermaid/skills/) | `render` | The [renderer](mermaid.md) uses Node.js and a Chromium-based browser. Visual review requires image access. |
| [Sessions](../plugins/sessions/skills/) | `orchestrator`, `worker` | Dispatch, messaging and independent review depend on [client controls](sessions.md#operating-limits). The [hooks](sessions.md#queue-and-hooks) need Python 3.9 or newer and, in Codex, your approval. |
| [Workshop](../plugins/workshop/skills/) | `interview`, `riff`, `converge` | Options can be presented in chat without a dedicated question tool. |

## Packaging

The [Codex catalog](../.agents/plugins/marketplace.json) and [Claude Code catalog](../.claude-plugin/marketplace.json) point to the same plugin directories. Each directory contains a root Agent Plugins 1.0 `plugin.json` for Codex, except Sessions, which uses [`.codex-plugin/plugin.json`](sessions.md#portable-release) so that its hooks load. Each also has a matching `.claude-plugin/plugin.json` for Claude Code and one shared `skills/` tree. Bump both versions together.

Each skill's [`description`](https://agentskills.io/specification#description-field) explains what the skill does and when to use it. Both clients can read this field. Some skills also include an `argument-hint` for Claude Code's command menu.

## Verification

Run these commands from the repository root.

- `python -B -m unittest discover -s tests/marketplace -v` checks [catalog and manifest parity](../tests/marketplace/test_catalog.py) and that no plugin links outside its folder. GitHub runs it and the Sessions tests on every pull request.
- `python -B tests/marketplace/install.py -v` requires the Codex and Claude Code CLIs on PATH. The [install test](../tests/marketplace/install.py) registers the checkout in temporary profiles, installs each plugin, queries the Codex app server's `skills/list` and checks Claude Code's installed skill inventory. It makes no model calls.
- Run the [Sessions packaging checks](sessions.md#verification) and [Mermaid renderer tests](mermaid.md#tests) separately.
