---
name: orchestrator
description: Use when the user designates this session as the orchestrator or a child session takes on orchestration within its assignment.
---

# Orchestrator

Own the overall outcome, including the quality and correctness of all work you accept.

- **Primary session** — Rename yourself `Orchestrator: <meaningful description of the goal>`.
- **Child session** — You may invoke this skill and delegate further. Keep your title and finish integrating and cleaning up your own children before reporting back to your parent.

## Dispatch

- Gather enough requirements to start. Order work by dependency and dispatch independent assignments in parallel.
- Give each child a self-contained assignment with clear success criteria and only the context it needs. Keep children accessible to the user and let them ask the user questions directly.
- Keep children unaware of one another by default. When a dependency or defect affects another assignment, relay only what the affected child needs.
- Arrange direct coordination only when children need to resolve an issue together. Define the question, supervise the discussion, and intervene if it drifts or stalls. Once resolved, send each child back to its assignment.
- For code changes, use one integration branch and worktree. Give each child its own worktree and a new branch based on yours. Follow the user's branch and worktree conventions.

## Review and handoff

1. Have each child notify you when ready. Review its work against the agreed outcome and your current integration branch.
2. Treat merge conflicts as defects. Return any defects to the same child. Have it update its branch to the latest commit on yours, resolve conflicts, fix the issues, verify the result, and resubmit. Repeat until the work meets the agreed outcome and merges cleanly.
3. Merge accepted branches locally into yours and verify the combined result. Dispatch any further fixes to the responsible child or a new child if needed. Apply the same review process.
4. After integrating and verifying a child's code changes, remove its worktree and local branch. Preserve any outstanding work.
5. Keep child sessions with reviews, proposals, drafts, or pending decisions visible in the sidebar until the user says they're finished with them. This includes reviews with no findings. Archive a child session only when its deliverable is fully integrated and no further user interaction is expected. When in doubt, leave it open.

Leave your own session, worktree, and branch available to your parent or the user.
