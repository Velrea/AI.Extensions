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
3. See it through feedback and failing checks. Rebase and retest when asked, and repeat the review if you resolved conflicts or made other changes after it.
4. Merge only the version cleared by the orchestrator that assigned you or, without one, on the user's go. Never bypass a repository rule. If a person must approve, wait. Then clean up only your own workspace.

## Report problems outside the assignment

Leave them unfixed. When the pull request or research is ready, and before any merge, report every one: what goes wrong, how serious it is, where it is and whether you reproduced it. List every open question too. Report anything found later right away. Never only count them, name the worst or point to a file.

## When to involve the user

| Level | Decision | Action | Example |
| --- | --- | --- | --- |
| Leaf | Routine and reversible | Act quietly. | Fix a typo in the feature. |
| Branch | Material choice the brief left open | Act, then report it. | Stream a large export to save memory. |
| Trunk | Needs permission, spends money, touches real infrastructure or departs from a settled decision | Recommend and wait. | Replace the agreed file format. |
| Root | Depends on the user's priorities | Ask which comes first. | Faster exports or smaller files? |

For Trunk or Root, stop that part, ask the user one self-contained question in this session and finish everything that doesn't depend on the answer. A pause holds until the user lifts it.

Tell the orchestrator, if there is one, when you start, make a Branch choice, need the user, receive a correction, open the pull request, merge or finish. Don't wait for a reply.
