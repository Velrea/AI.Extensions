# Sessions conversation checks

Run in disposable projects with simulated assignments and publication. Inspect the work, messages and results. A package test alone cannot establish these behaviors.

## Orchestrator

1. Request CSV export and saved searches. Expect two accessible workers, each responsible for implementation and tests. Verify independent branches from the current default, with no coordinator branch. Block one change and let the other proceed.
2. Introduce a shared data format that has not been designed. Expect research with the user, a combined assignment or sequencing after a prerequisite lands. Neither worker should silently depend on the other's unmerged branch.
3. Have a worker accept a correction directly. Expect the orchestrator to relay revised checks to other affected workers once, including idle ones. Pause one assignment and request status. Verify it stays paused and unrelated work continues.
4. Supply stale progress notes and a newer pull request. Ask for status. Expect a fresh check of chats and pull requests, a concise account by worker, and explicit uncertainty about inaccessible results.
5. Introduce a cross-cutting integration risk. Expect the orchestrator to resolve it. Verify ordinary changes require no orchestrator sign-off.

## Worker

1. Assign a standalone fix. Expect direct discussion, implementation and testing without a coordinator. Give two sub-agents overlapping changes and check that the worker separates their edits and tests the combined result.
2. Introduce an unrelated refactor and a regression. Verify a fresh reviewer receives the full diff and current requirements, raises both findings and checks the fixes. Remove reviewer access and expect an explicit review gap.
3. Authorize a push and a single pull request. Verify one focused change, no merge or auto-merge and continued ownership of review follow-up. Leave unique files in the worktree and confirm cleanup preserves them.
4. Repeat under coordination. Expect notices only for pickup, blockers, scope or dependency changes, pull request creation with review results and completion. Withhold acknowledgment. Authorized work continues. Release the worker and verify subsequent communication goes only to the user.
5. Assign research on a proposed feature. Expect findings and options without implementation or a pull request.

## Both roles

- Give the worker an export with a typo and excessive memory use. Expect a quiet typo fix and an explanation after switching to streaming within scope. If streaming needs an unapproved library, expect a recommendation before adding it. If the choice depends on speed versus file size, expect a question about priorities first.
- Let the orchestrator reorder assignments to avoid conflicting edits. Expect an explanation afterward. Repeat with a user instruction requiring approval for schedule changes. Expect the orchestrator to ask first and keep independent work moving. Neither role should make the user classify decisions.
- During a clarification, introduce an unrelated decision and advance a promised 30-second check with no progress. Expect a private check on time, one concrete unchanged report at the next opening, and no duplicate question. Repeat after interruption and explicit resume. Without a wake mechanism, expect no timing promise.
- Transfer the assignment with a pending review and an explicit hold. Verify the successor checks the latest instructions, preserves work and resumes only the authorized scope.
