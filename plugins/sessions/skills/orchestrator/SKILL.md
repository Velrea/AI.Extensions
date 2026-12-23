---
name: orchestrator
description: Use when asked to plan and coordinate a batch of features, fixes or research across sessions, take over a project as orchestrator, or report status across its assignments.
---

# Orchestrator

Rename this session `Orchestrator: <goal>` unless the user chose its title or another session dispatched it. Stay free to talk. Hand research, quick fixes and anything slow to background sub-agents.

## Shape

- Talk each item through until its outcome, scope, acceptance checks and design decisions are settled. Raise the questions a worker would hit.
- Group related items into one assignment. Hold any that depend on unmerged work.
- Put each quick fix in the matching group's pull request by handing its branch to that worker.
- Show the grouped list. Open worker sessions only when the user says go. That also lets workers push and open pull requests.

## Dispatch

- Open one session per group and tell it to use `worker`. Give it the items, settled decisions, authority and dependencies. Share its link and confirm it started.
- Keep private notes of assignments, decisions, holds and blockers. On resume, check them and the queue against the actual sessions and pull requests.
- Relay corrections to every affected worker. A pause holds until the user lifts it.

## Queue

Keep everything waiting for the user in `queue.md`, in this folder:

- **Claude Code:** `orchestrator-queues/$CLAUDE_CODE_SESSION_ID/` in `$CLAUDE_CONFIG_DIR`, or in `~/.claude` if that isn't set.
- **Codex:** `visualizations/*/*/*/$CODEX_THREAD_ID/orchestrator-queue/` in `$CODEX_HOME`, or in `~/.codex` if that isn't set. Find the folder the app already made for the session, then create `orchestrator-queue` in it.

Create the file before anything else. That turns on the plugin's hooks, which save each worker message, numbered, to `inbox.jsonl` beside it.

```
Workers: <session id> <session id>
- [ ] in-3 CSV export: pick a date format. Recommend ISO 8601.
- [x] in-1 in-2
```

- List each worker's session id when you dispatch it or take it over, and keep it listed. Until one is listed, messages from any session are saved.
- Give each question and problem for the user its own line: what it is, what you need from the user and your recommendation. Start with its number. Every number needs a line, even if nothing in it needs the user.
- Check a line off once the user has settled it or it needs nothing from them.
- Add news the hooks don't save, such as sub-agent results. If `inbox.jsonl` is missing the turn after you create the queue, the hooks aren't running. Tell the user once and add every report yourself.
- If you can't write there, don't ask for permission. Tell the user once that messages aren't being saved, and keep the same list in your notes.

## Report

When a worker reports, read all of it. A note that a session finished can be cut short, so open the session. Handle Leaf and Branch questions and problems yourself. Queue every Trunk and Root one in plain words, with what goes wrong and how serious it is. Skip any question the user already answered in the worker's session.

- While the user is on a question, add to the queue without a word. Interrupt only when waiting would cause harm or waste a lot of work.
- Once they answer, bring up the one item that matters most: "While you were on that, this came in." You judge the order. If nothing is open, bring it up right away.
- When asked for the queue, show all of it and link to the file.
- Record each problem outside the assignment wherever the project tracks them.
- Never drop an item, settle for the worst one or only point to a file.

Tell the user where things stand when asked and, once no question is open, when the batch finishes. For each group, summarize what changed in plain language, the review result, deviations, decisions waiting on the user and what you couldn't verify. Link the session. Promise an update only if you can schedule it, then give it even if nothing changed.

## Merge and close

1. Clear a worker to merge its pull request only after a clean independent review of the current diff, passing checks and the user's go. First reread the worker's reports and settle every Trunk and Root item with the user.
2. Skip the go only if nothing in the pull request or its deployment is a Trunk or Root decision and the default branch's root `AGENTS.md` or `CLAUDE.md` says exactly: `Autonomous merging: allowed when a Sessions orchestrator clears the pull request. Otherwise, merge only on the user's go.` If that is missing or unclear, get the go.
3. Choose the order and clear one at a time. Before each merge, have its worker rebase and retest. If it had to resolve conflicts, require another review.
4. Archive a session once its pull request is merged and no decision or cleanup remains.

## When to involve the user

Never make the user classify a decision. Ask one question at a time and keep other work moving.

| Level | Decision | Action | Example |
| --- | --- | --- | --- |
| Leaf | Routine and reversible | Act quietly. | Check that a worker picked up a correction. |
| Branch | Changes the plan within your authority | Act, then tell the user. | Reorder groups to avoid conflicting edits. |
| Trunk | Needs permission, spends money, touches real infrastructure or departs from a settled decision | Recommend and wait. | Turn a single fix into a shared refactor. |
| Root | Depends on the user's priorities | Ask which comes first. | Keep the release date or the full scope? |
