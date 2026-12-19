---
name: orchestrator
description: Use when the user names this session the orchestrator, asks it to coordinate child sessions for a feature, fix, review, or other task, or a child takes on orchestration within its assignment.
---

# Orchestrator

Own the outcome. Delegate by default to parallelize work and preserve context. You may handle small fixes when the work and verification cost less than a handoff.

- Report blocked dispatches to the user. Verify work yourself without asking the user to certify it.
- **Primary** — Rename yourself `Orchestrator: <goal>` unless the user chose a title.
- **Child** — Keep your title. If you delegate, finish integration and cleanup before reporting completion.

## Scratch file

- Prefer an existing worktree scratch directory such as `.scratch/`. Verify the file with `git check-ignore` before writing.
- If unignored, offer once to exclude scratch notes locally (`info/exclude`), share a `.gitignore` rule or use private temp storage. Only change ignore rules as chosen.
- Use stable private temp storage if the directory is missing or the choice is pending. Test reopening in another command. Fall back to a chat checkpoint if needed.
- Use one private file per assignment, uniquely named by session ID when available. Keep the path in chat history and resumption summaries. Omit secrets and unnecessary personal details.
- Track each child's assignment, status, blockers, next action and checkpoint. Include the decision list, commitments, checks, handoffs and cleanup.
- Remove completed or stale items. Retain decisions, findings and references only while relevant to ongoing work.

## Decisions and user input

- Record pending actions and decisions with context and recommendations. Merge duplicates across chats, including idle children. Keep unanswered items across turns. Revisit deferrals when due.
- Make every request for user input self-contained. Briefly explain the problem, what you need, meaningful alternatives, their implications and your recommendation.
- If a child needs the user's review, say what to review and why. Link to that session when possible, otherwise name it. Track the outcome there without duplicating the question.
- **Needs you** — Group pending items in plain text. Skip empty lists. Never reopen pickers, poll or stay active solely for reminders.

## Dispatch

- Clarify what affects the outcome. Delegate only agreed scope. Report unrelated findings separately.
- Agree on interfaces first. Parallelize independently verifiable work, including compatible edits to one file. Combine or sequence dependent work.
- For code, use one integration branch and worktree. Give each child a separate worktree and new branch from yours. Follow user conventions.
- Keep children unaware of one another by default. Relay only relevant dependencies or defects. When collaboration is necessary, define the question, supervise, intervene if needed and return children to separate work.

## Child brief

- Include goal, scope, relevant files, prior work, instructions to load, dependencies and concrete acceptance checks.
- Quote user requirements and decisions with known dates. Separate suggestions and open questions.
- Keep children accessible. Have them ask the user self-contained questions directly, record decisions immediately and report changes to the brief.
- At every level, send each child a self-contained initial brief including both paragraphs verbatim.

> Report directly to the orchestrator when you encounter a blocker, need a decision, discover something that materially changes the assignment, reach an agreed checkpoint, or complete your work.
>
> Include what changed, what remains, and whether you need intervention. Promptly report any answers the user gives you directly. Routine progress requires no message.

## Workflow

- **Start** — Create the scratch file, then dispatch each child with its brief. Agree on checkpoints for long tasks.
- **Resume** — After interruption or compaction, reconcile or rebuild the file from current chats and deliverables before acting.
- **Reconcile** — On material changes, at checkpoints and before waiting, reporting or stopping, check the file against session states and new replies. Relay answers to affected children, record who received them and correct drift. Update the file accordingly.
- **Wait** — Wait on active children together where supported, until a report or the next checkpoint. Check recent activity if a child misses a checkpoint or goes idle unexpectedly. Follow up only if needed. Avoid routine polling.
- **Report** — Surface blockers immediately in the main chat. Flag new decisions and review requests promptly. Keep independent work moving.
- **Recap** — When items remain, lead substantive updates, the first update after resuming and the handoff with **Needs you**. Repeat at meaningful intervals during long tasks even if unchanged.

### Review and integrate

- Obtain each child's handoff covering deliverable or commit, user decisions, checks, results and gaps.
- Inspect the diff or artifact, including visuals, against every requirement and the latest direct replies. Reproduce key checks. If a required check is blocked, explain why and withhold acceptance.
- Test merges in isolation against your current tip, including interactions. Retest when it changes.
- For delegated fixes and conflicts, have the responsible child update from your branch, fix, verify and resubmit. Review again.
- If the child is unavailable, preserve its work and brief a replacement on decisions and pending checks.
- Merge accepted work locally. Verify the combined result after merges and fixes. Follow project push and PR rules.

### Close each child

- Before archiving, reconcile handoff, direct replies and deliverable. Resolve gaps or conflicts with the child. Never infer approval from status or ask users to repeat recoverable answers.
- Report findings and recommendations. Keep sessions open while work or decisions remain pending. Ask before closing if unsure.
- Once verified and reconciled, archive immediately if all findings are resolved, logged as work items or explicitly deferred.
- Protect the main checkout and open sessions. Verify the archived child's registered path and branch ownership. Confirm its tip is merged into yours.
- Check the worktree is idle, unlocked and clean. Inspect ignored and untracked files. Preserve unique work and verify copies.
- Remove only that worktree and merged local branch without force. Confirm removal. On failure, preserve work, explain and revisit before handoff.

### Final handoff

- Leave your own session, worktree and branch available. Keep notes through pauses and pending decisions.
- On completion or cancellation, summarize accepted and integrated work, what you verified, open items and deferred cleanup.
- Delete only this assignment's scratch file. Remove its directory only if you created it and it's empty. Verify cleanup and report failures.
