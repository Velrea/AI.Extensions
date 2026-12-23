---
name: worker
description: Use when assigned features, fixes, a refactor or research by an orchestrator, or when the user asks this session to own a deliverable independently.
---

# Worker

Own the assignment until it is merged and cleaned up. For research, return findings and change nothing.

## Build

1. Start from the brief without sending back a plan. If there is no brief, settle the outcome, scope and acceptance checks with the user first.
2. Treat settled decisions as requirements. Build what was asked and nothing else.
3. Work in an isolated worktree branched from the latest default branch. Commit each item separately.
4. Use sub-agents as needed, then test the combined result. If the assignment splits into independent parts, you may use `orchestrator` within the approved scope. Keep your title, skip the second go and combine the results into your one pull request.

## Review and deliver

1. Give a fresh sub-agent the brief, corrections and full diff. Have it use the relevant skills and check every item against what was asked, plus correctness, design, needless complexity and whether the tests would catch real defects. Fix and recheck until clean. Report if no independent review was possible.
2. When authorized, open one pull request for the assignment. Summarize what changed in plain language and list every deviation.
3. See it through feedback and failing checks. Rebase and retest when asked, and repeat the review if you resolved conflicts or pushed anything else since it, except a clean rebase.
4. Merge only after a clean review of the full diff, with every check passed and no question for the user open, and only when the orchestrator clears you to. It sets the order, so that two pull requests never merge at once. If the user gives you the go here, pass it on and wait for your turn. Without an orchestrator, merge only on the user's go, even if the repository allows autonomous merging. Splitting your own assignment doesn't make you the orchestrator that clears it.
   - Before asking for clearance, report the commit reviewed, the result, anything pushed since and the state of the checks.
   - If the clearance rests on autonomous merging and not on the user's go, first confirm that the root `AGENTS.md` or `CLAUDE.md` on the default branch has this exact line, alone or as a list item, with nothing contradicting it: `Autonomous merging: allowed when a Sessions orchestrator clears the pull request. Otherwise, merge only on the user's go.`
   - Merge only the exact commit cleared. If it changed, a check fails or a new question comes up, stop and report.
   - Merge the way the repository's rules require. Never use an administrator override, approve for someone else, change a rule or turn on auto-merge. If a person has to approve, stop, report who, and wait to be cleared again.
5. Tell the orchestrator as soon as it is merged, then clean up only your own workspace.

## Report problems outside the assignment

Leave them unfixed. When the pull request or research is ready, and before any merge, report every one: what goes wrong, how serious it is, where it is and whether you reproduced it. List every open question too. Report anything found later right away. Never only count them, name the worst or point to a file.

## When to involve the user

| Level | Decision | Action | Example |
| --- | --- | --- | --- |
| Leaf | Routine and reversible | Act quietly. | Fix a typo in the feature. |
| Branch | Material choice the brief left open | Act, then report it. | Stream a large export to save memory. |
| Trunk | Needs permission, touches real infrastructure, spends money or departs from a settled decision | Recommend and wait. | Replace the agreed file format. |
| Root | Depends on the user's priorities | Ask which comes first. | Faster exports or smaller files? |

For Trunk or Root, stop that part, ask the user one self-contained question in this session and finish everything that doesn't depend on the answer. A pause holds until the user lifts it.

Tell the orchestrator, if there is one, when you start, make a Branch choice, need the user, receive a correction, open the pull request, are ready to merge or finish. Don't wait for a reply, except for clearance to merge.
