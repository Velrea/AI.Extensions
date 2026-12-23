# Sessions orchestration

December 20, 2026

Keep coordination lightweight. A user should be able to work directly with one worker, get an accurate overview from the orchestrator and have each deliverable independently checked.

## Decided

- Keep the skill short. Let active sessions bring their own questions, findings and blockers directly to the user. A session released to work independently no longer reports to or waits for its former coordinator.
- On request, reconcile the assignments with current work and summarize each worker's purpose, verified progress, blockers and next action. Distinguish what a worker reported from what someone else checked.
- Keep each discussion on one concrete topic through clarification. Use full names, explain what changed and identify who does what next and when. Ask one self-contained question with scope, alternatives, consequences and a recommendation. Honor answers given in any session.
- Honor promised updates even when nothing changed. Check at the agreed time, preserve the obligation through interruption and report once at the first safe opening.

## Delivery model

- Settle each item with the user and dispatch only on their go. Give one session a group of related items and one pull request. Branch from the latest verified `main` in its own worktree. Let that worker coordinate sub-agents on the same branch with clear file ownership and test the combined result.
- Resolve dependencies before dispatch. Combine inseparable work, wait for a prerequisite to land or use a separate research session to explore the design with the user. Avoid chains of unmerged branches.
- Have the worker request an independent review from a fresh sub-agent against the user's requirements. Inspect the full diff, reproduce key checks and challenge unrelated refactoring, duplication and unnecessary complexity. Return findings to the worker for correction and recheck. Repeat the review when a rebase needed conflict resolution.
- Once authorized, the worker opens the pull request and handles follow-up. The orchestrator orders and performs merges after the user's go. If the repository [allows autonomous merging](../sessions.md#autonomous-merging), the orchestrator clears each merge and the worker carries it out. A clean review alone grants no publishing or merge authority.
- Keep the two skills standalone. Use a private project inventory, one [queue](../sessions.md#queue-and-hooks) of what waits for the user and hooks that only save worker messages. Add no database, timers or mandatory acknowledgments.

## Open work

- Try two unrelated assignments and confirm either can ship while the other is blocked.
- Exercise the conversation in chat and voice. During a clarification, introduce an unrelated decision and let a 30-second promise expire. Expect one unchanged update at the next opening and the separate decision later. Simulated wait checks cannot establish conversational judgment, audible delivery or an idle host's ability to wake.
