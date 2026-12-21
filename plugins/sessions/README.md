# Sessions

Talk directly to the chat doing the work. When several assignments are underway, ask the orchestrator for a current overview of progress, blockers and next steps.

- **Orchestrator** divides a project into independent assignments and coordinates the workers.
- **Worker** takes one assignment through implementation, independent review and delivery. You can use it on its own.

## Install

In Codex, run

```bash
codex plugin marketplace add Velrea/AI.Extensions
codex plugin add sessions@ai-extensions
```

In Claude Code, run

```bash
claude plugin marketplace add Velrea/AI.Extensions
claude plugin install sessions@ai-extensions
```

## Try it

| Role | Codex | Claude Code |
| --- | --- | --- |
| Orchestrator | `$sessions:orchestrator` | `/sessions:orchestrator` |
| Worker | `$sessions:worker` | `/sessions:worker` |

For a project, try “Coordinate separate sessions for CSV export and saved searches. Give me a link to each worker.”

For one change, try “Own the CSV export feature, including tests and an independent review.”

Sessions needs no hooks or runtime dependencies. Dispatch requires a client that can open accessible chats. Independent review requires sub-agent support. Agent Plugins 1.1 clients can use the [portable build](../../docs/sessions.md#portable-release).
