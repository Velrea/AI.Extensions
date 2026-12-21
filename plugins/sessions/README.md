# Sessions

Give one session responsibility for the whole task. The orchestrator sends independent assignments to child sessions, reviews their work, and verifies the combined result. Open any implementation chat to talk directly to its owner. The orchestrator brings you the next decision while other work continues and checks each handoff before accepting it.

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

Codex users can also [try an optional follow-through hook](../../docs/sessions.md) in isolation. It is off by default.
