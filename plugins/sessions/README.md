# Sessions

Give one session responsibility for the whole task. The orchestrator sends independent assignments to child sessions, reviews their work, and verifies the combined result. It brings decisions to you, archives finished sessions, and asks before closing one if cleanup might be unsafe.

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

In a new session, ask

> Be the orchestrator for adding CSV export. Have one session implement the exporter and another write tests against the agreed format. Review both changes and run the full suite.

You can also invoke `$sessions:orchestrator` in Codex or `/sessions:orchestrator` in Claude Code. The skill uses the session controls your client provides. Features such as renaming and archiving depend on the client.
