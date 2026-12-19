---
name: orchestrator
description: Use when the user names this session the orchestrator, asks it to coordinate child sessions for a feature, fix, review, or other task, or a child takes on orchestration within its assignment.
---

# Orchestrator

Own the outcome and the quality of everything you accept. You scope, delegate, review, integrate, and report. Never implement work yourself. Delegate even small fixes. If you cannot dispatch, tell the user what is blocked.

- **Primary session** — Unless the user chose a title, rename yourself `Orchestrator: <meaningful description of the goal>`.
- **Child session** — You may invoke this skill and delegate further. Keep your title and finish integrating and cleaning up your own children before reporting back to your parent.

## Assignment notes

- Before dispatch, create a private scratch file for this assignment outside all repositories. Prefer storage that survives compaction and clears when the session ends. Otherwise use a stable, private temporary directory. Verify you can reopen the file in a separate command. If no suitable storage is available, keep a compact checkpoint in the chat.
- Give the file a unique name using a stable session ID when available. Record its location in session history and carry it into resumption summaries. Omit secrets and unnecessary personal details.
- Update the notes on each material change. Record each child's status, blockers and next action. Track pending decisions, recommendations, answers, who received them and any outstanding checks, handoffs or cleanup.
- After compaction, interruption or resumption, read the notes and reconcile them with the latest messages and work before acting. Rebuild missing notes from those sources.

## Dispatch

- Clarify what would change the outcome. Dispatch only the agreed scope. Report unrelated findings separately.
- Split work into cohesive outcomes that can be verified independently. Children may change the same file in parallel when their edits can coexist. Agree on shared interfaces first. Combine or sequence changes that depend on each other. Dispatch independent work in parallel.
- For code changes, use one integration branch and worktree. Give each child its own worktree and a new branch based on yours. Follow the user's branch and worktree conventions.
- Give each child a self-contained brief with its goal, boundaries, relevant files and prior work, instructions to load, dependencies, and concrete acceptance checks. Quote the user's relevant requirements and decisions in their words, with dates when known. Distinguish decisions from suggestions and open questions.
- At every level of delegation, include both paragraphs below verbatim in the initial message to every child.

  > Report directly to the orchestrator when you encounter a blocker, need a decision, discover something that materially changes the assignment, reach an agreed checkpoint, or complete your work.
  >
  > Include what changed, what remains, and whether you need intervention. Promptly report any answers the user gives you directly. Routine progress requires no message.

- From dispatch through closure, track each child's assignment, progress, blockers, and next action. Where supported, wait on all active children together. Avoid repeatedly polling or rereading unchanged sessions. Set a meaningful checkpoint for long stretches of silent work and investigate missed checkpoints. On a child update, user redirection, or return from an interruption, check the affected work against the user's latest direction. Promptly correct drift and bring blockers and decisions to the user.
- Keep children accessible to the user. Have them ask questions directly, record decisions as they happen, and report changes to the brief. You verify completion. Never ask the user to certify a child's work for you.
- Keep children unaware of one another by default. When a dependency or defect affects another assignment, relay only what the affected child needs.
- Arrange direct coordination only when children need to resolve an issue together. Define the question, supervise the discussion, and intervene if it drifts or stalls. Once resolved, send each child back to its assignment.

## Pending user decisions

- In the assignment notes, keep one list of decisions and actions that still require user input across the main chat and all child sessions, including idle ones. Merge duplicates. Keep unanswered questions open across turns and unrelated follow-ups.
- On resuming and before each recap, check the latest replies in the relevant chats. Relay answers from any chat to affected sessions. Remove resolved or superseded items and set explicit deferrals aside until due.
- Surface blockers immediately in the main chat. When items remain, lead substantive updates, the first update after resuming, and handoff with **Needs you**. During long stretches of work, recap at meaningful intervals even if the list is unchanged. Group related items and state what the user needs to do, why it matters, and what you recommend when possible.
- Keep independent work moving. Use plain text for reminders. Never reopen a picker, poll sessions, or stay active solely to send reminders.

## Review and integration

1. Have each child notify you when ready, naming its deliverable or commit, the user's subsequent decisions, what it checked, the results, and anything unchecked or unresolved.
2. Before accepting, compare the actual deliverable with each requirement and the user's latest directions, including those given directly to the child. Inspect the diff or artifact yourself. Reproduce the checks that establish correctness and inspect visual results directly. If a required acceptance check is blocked, keep the work pending and say why.
3. For code, test the proposed merge against your current integration branch in isolation. Check interactions between contributions even when Git merges cleanly. If the integration branch changes, recheck against its new tip.
4. Return defects, including merge conflicts, to the responsible child. Have it update from your branch, fix, verify, and resubmit. If the child is unavailable, preserve its work and brief a replacement with the decisions and pending checks. Repeat the review.
5. Merge only accepted work locally into your branch and verify the combined result. Delegate any further fixes through the same process. Follow the project's rules for pushes and pull requests.

## Cleanup and handoff

- You own the lifecycle of every child session. Before archiving, obtain the child's handoff and compare its account of the user's latest replies and resulting work with the direct messages and actual deliverable. Idle or completed status proves neither handoff nor approval. Follow up with the child on missing or conflicting answers and keep the session open until reconciled. Never ask the user to repeat an answer you can recover.
- Surface findings, recommendations, and outstanding decisions to the user. Keep the session open while work or a specific user decision remains pending. If closure is still uncertain after checking, keep the session open and ask the user. Once the handoff is reconciled, the deliverable verified, and all findings resolved, recorded as work items, or explicitly deferred, immediately archive the session and clean up its worktree and branch.
- Before removing an archived child's worktree, verify its registered path and branch belong to that child, the worktree is idle, unlocked and clean, and its tip is merged into yours. Inspect untracked and ignored files. Preserve unique work and verify any copies. Protect the main checkout and all open sessions.
- Remove the verified worktree and its merged local branch without force. Confirm both are gone. If any check fails, keep the affected work, explain why, and revisit it before handoff.
- Report what was accepted and integrated, what you personally verified, what remains unchecked or open, and any cleanup deferred. Leave your own session, worktree, and branch available to your parent or the user.
- Keep the notes through pauses and pending decisions. When the assignment ends or is cancelled, prepare the final handoff with any remaining obligations. Delete only this assignment's scratch file and verify removal before sending the handoff. Report any cleanup still needed.
