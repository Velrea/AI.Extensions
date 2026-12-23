# Sessions

Talk a batch of work through, say go, and come back to a plain-language report of what got done and what needs you.

- **Orchestrator** settles the work with you, hands related items to the same worker, reports back and has workers merge in turn when you approve. News that arrives while you're on a question waits its turn.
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

## Let routine work merge without you

Nothing merges without your go unless the repository's root `AGENTS.md` or `CLAUDE.md` has this exact line:

```
Autonomous merging: allowed when a Sessions orchestrator clears the pull request. Otherwise, merge only on the user's go.
```

Decisions that are yours still wait for you, and branch protection and required reviewers still apply.

## Turn on the hooks

Small [hooks](../../docs/sessions.md#queue-and-hooks) save messages from your workers to a file, so keeping them doesn't depend on the orchestrator's memory. They leave out sub-agent results and background task notices, which the orchestrator reads itself. They need Python 3.9 or newer.

- **Codex and the ChatGPT desktop app** skip the hooks until you approve each one under **Settings > Hooks**, or with `/hooks` in the CLI. Expect to approve them again after an update.
- **Claude Code** runs them once the plugin is installed.
- **ChatGPT on the web and mobile** has no documented hooks. The orchestrator follows the same rules from its instructions alone.

You can [turn them off](../../docs/sessions.md#turn-the-hooks-off) at any time.

## Requirements

Dispatch requires a client that can open accessible chats. Independent review requires sub-agent support. Agent Plugins 1.1 clients can use the [portable build](../../docs/sessions.md#portable-release).
