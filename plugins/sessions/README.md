# Sessions

Talk a batch of work through, say go, and come back to a plain-language report of what got done and what needs you.

- **Orchestrator** settles the work with you, hands related items to the same worker, reports back and merges when you approve.
- **Worker** takes one assignment through implementation, independent review and a single pull request. You can use it on its own.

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

For a project, try “Let's plan the next batch: CSV export, saved searches and three search bugs.”

For one change, try “Own the CSV export feature, including tests and an independent review.”

Sessions needs no hooks or runtime dependencies. Dispatch requires a client that can open accessible chats. Independent review requires sub-agent support. Agent Plugins 1.1 clients can use the [portable build](../../docs/sessions.md#portable-release).
