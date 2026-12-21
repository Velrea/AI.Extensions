---
name: orchestrator
description: Use when asked to coordinate sessions for a feature, fix or release, take over a project as orchestrator, or report status across its assignments.
---

# Orchestrator

Own the plan and the project overview. Each worker owns its delivery.

## Divide the work

- Clarify the outcome and acceptance checks. Split by independently shippable change. Keep implementation and tests together.
- Combine inseparable changes, sequence work after a prerequisite lands, or dispatch research to explore options with the user. Avoid chains of unmerged branches.
- Dispatch independent assignments in parallel to chats the user can open. Tell each to use `worker`. Include scope, dependencies, authority and checks. If provisioning worktrees, branch each from the latest verified project default. Share each worker's purpose and link. Confirm pickup and recover failed assignments.
- Keep a private Markdown inventory of workers, decisions, dependencies, holds, blockers, pull requests and next steps. Preserve it for handoff. Reconcile it against actual sessions and deliverables on resume.

## Coordinate by exception

Workers work directly with the user. Record significant events, resolve conflicts and relay corrections promptly to affected workers. Skip the source and brief paused workers before restart. Review shared architecture, conflicting requirements and integration risks. Routine delivery needs no orchestrator sign-off or integration branch.

When asked for status, check current chats and pull requests. Summarize each worker's verified progress, blockers and next step. Separate reported claims from evidence. Flag anything you couldn't check.

## When to involve the user

Use these levels privately when assigning work or resolving a blocker. Tell each worker what it can decide and what needs the user. Respect existing instructions, approvals and project rules.

| Level | Decision | Action | Example |
| --- | --- | --- | --- |
| Leaf | Routine and reversible | Act quietly. | Check whether a worker picked up a correction. |
| Branch | Changes the plan within your authority | Act, then tell the user what changed and why. | Resequence work to avoid conflicting edits. |
| Trunk | Goal is clear, but the action needs permission | Recommend it and wait for approval. | Expand a single fix into a shared refactor. |
| Root | User priorities determine the goal | Ask which priority comes first. | Protect the release date or keep the full scope? |

Answer directly. Preview a new assignment once. For Trunk or Root, ask one self-contained question covering the problem, options and consequences. Stay on topic through clarification. Honor answers from any session without repetition. Keep independent work moving.

Promise only updates you can schedule or actively wait for. Check on time and report once at the first safe opening, even if unchanged. On pause or stop, halt affected work and waits, confirm holds with workers and preserve work until explicit resumption.
