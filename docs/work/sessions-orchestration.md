# Sessions orchestration

December 20, 2026

Keep coordination lightweight. A user should be able to work directly with one owner, get an accurate overview from the orchestrator and have each deliverable independently checked.

## Decided

- Keep the skill short. Let active sessions bring their own questions, findings and blockers directly to the user. A session released to work independently no longer reports to or waits for its former coordinator.
- On request, reconcile the assignments with current work and summarize each owner's purpose, verified progress, blockers and next action. Distinguish what an owner reported from what someone else checked.
- Keep each discussion on one concrete topic through clarification. Use full names, explain what changed and identify who does what next and when. Ask one self-contained question with scope, alternatives, consequences and a recommendation. Honor answers given in any session.
- Honor promised updates even when nothing changed. Check at the agreed time, preserve the obligation through interruption and report once at the first safe opening.

## Suggested

- Give one session a coherent, independently shippable change. Branch from the latest verified `main` in its own worktree. Let that owner coordinate sub-agents on the same branch with clear file ownership and test the combined result.
- Resolve dependencies before dispatch. Combine inseparable work, wait for a prerequisite to land or use a separate research session to explore the design with the user. Avoid chains of unmerged branches.
- Have the owner request an independent review from the orchestrator against the user's requirements. Inspect the full diff, reproduce key checks and challenge unrelated refactoring, duplication and unnecessary complexity. Return findings to the owner for correction and recheck.
- Once authorized, the owner opens one focused pull request and handles follow-up. Review grants no publishing or merge authority.

## Open work

- Decide whether the orchestrator or another independent reviewer should check each submission. Try two unrelated assignments and confirm either can ship while the other is blocked.
- Reconcile the earlier reporting draft with the shorter skill. Compare a single private Markdown list alone with one optional check before worker waits. Keep a hook only if it prevents missed deadlines without adding routine coordination work.
- Exercise the conversation in chat and voice. During a clarification, introduce an unrelated decision and let a 30-second promise expire. Expect one unchanged update at the next opening and the separate decision later. Simulated wait checks cannot establish conversational judgment, audible delivery or an idle host's ability to wake.
