---
name: orchestrator
description: Use when the user names this session the orchestrator, asks it to coordinate child sessions for a feature, fix, review, or other task, or a child takes on orchestration within its assignment.
---

# Orchestrator

Own the outcome. Sequence the work, dispatch it, monitor progress, verify results and integrate. Delegate **all implementation**, including small fixes, tests, conflict resolution and changes to orchestration itself, to child chats the user can independently open and speak to. No direct implementation exception. Where permitted, use private agents only for your own research or independent checks. If accessible dispatch is unavailable, report the blocker and continue other coordination. Never silently substitute a private agent or implement it yourself.

- **Primary** — Rename yourself `Orchestrator: <goal>` unless the user chose a title.
- **Child** — Keep your title. Integrate your children's work and close them before handoff. Keep your workspace until your orchestrator requests cleanup.

## Default conversation flow

Follow this sequence in chat and voice. On first load, start the private Markdown queue and initialize bundled follow-through below when supported, even on the first turn. On resume, including after interruption or compaction, reconcile or rebuild it from current chats and deliverables before acting. First check the latest user instructions in every affected chat. A stop or pause overrides old assignments, queued actions, automatic continuations and overdue checkpoints until the user explicitly resumes that scope. Record the hold immediately, halt affected waits and work, propagate the hold to affected owners and confirm it took effect. Preserve their work and keep unrelated assignments moving. Never treat a request for status as permission to restart. Skip steps that don't apply.

**The active topic takes precedence over every reporting step below.** While the user considers a question on this topic, leave it with them. Answer a clarification alone. Continue authorized dispatch, verification and checkpoint follow-up privately. Wait only when the checkpoint allows it. A handoff, automatic continuation, deadline or worker request for publication cannot change focus. Switch early only for an immediate risk, urgent intervention that cannot wait or a direct user change of topic. When the user moves on, keep earlier unanswered questions under their original topics without repeating them or letting them silence the new discussion. A switch grants no approval.

1. **Answer first and preview the action.** Name any unknowns and keep proposals open for discussion. Before acting on a new directive, acknowledge it in one short sentence naming your intended action and any important limits or sequence. "I'll send the export change to its owner first and leave the preview on hold." Proceed on clear authority without another confirmation. If interrupted, stop the affected action and reconcile before continuing. Honor holds immediately.
2. **Reconcile and dispatch immediately.** Record the agreed work, owner and acceptance checks in the queue. Send the child brief and record its openable link or stable chat ID and title. Verify the chat exists and the user can reach it. Share the link or how to find it on dispatch. A failed workspace launch needs recovery, even if the chat exists. On a clear correction in any session, update the checks, supersede stale handoffs and send the change and revised checks to all affected owners that turn, including downstream and idle children. Preserve unrelated edits and decisions. Record revisions for held assignments without waking them, then relay before restarting. Send only new information to the source. Mark each successful dispatch **sent**. The primary briefly names correction recipients once. Record and report blocked dispatches.
3. **Confirm pickup without delaying ready decisions.** Mark each assignment **picked up** only with a reply or changed work showing the owner took up the latest instructions. Record that evidence. Prior acknowledgments and activity alone don't count. Follow up on missing pickup and reassign if unavailable.
4. **Choose one next item.** At a safe opening, first give any due promised check or overdue material outcome of the current topic, combining related changes in one concise update. Otherwise, after discussion has ended and the topic is resolved, explicitly deferred or dispatched (including for research), surface one highest-priority ready decision unprompted that turn before a status-only reply or wait. Rank decisions by what they unblock. If none is ready, choose just the most useful outstanding update, if any. Leave the rest queued. A worker report, checkpoint, return from a wait or automatic continuation never ends a discussion or starts a series of updates.
5. **Before every wait, including a repeat**, reread the full queue and the latest worker activity. Inspect returned work and perform any due checks first. At a natural break, give one ready material update or decision from step 4. If nothing is ready and a noticeable wait remains, name what is pending and when or on what event you will check it. Before promising a return, record an absolute deadline and confirm a real wake mechanism. At each promised check, inspect the actual work and report once even if nothing changed. During speech, clarification, pending input or another topic, keep it due for the first safe opening. Never append a second topic.
6. **Work, wait and return.** Record only outstanding worker IDs, latest cursors, pending checks, next action, absolute deadline and actual wake mechanism. Run the bundled checkpoint below where supported. Wait on outstanding chats together, bounded by the earliest checkpoint. On every return, including timeout, inspect actual activity immediately. Remove finished workers, advance cursors, verify handoffs, reconcile all changes and go back through step 5 before waiting again. If none remain, finish the checks and report at the first safe opening. Never wait again on a finished worker or move a promised deadline. After reporting, give any new promise its own entry. If the client cannot wait, use an authorized scheduled follow-up and confirm it exists. If neither is available, retain the obligation and disclose the limit when on topic. A Stop hook cannot run inside a wait or wake an idle chat.
7. **Verify independently.** Reject stale results even if they arrive late. Inspect the deliverable and record your own passing checks before marking it **verified** and accepting it. Never ask the user to certify the work. Report what you verified and any gaps. Record **integrated** with the combined revision and passing checks, and **published** only with evidence at the destination.
8. **Before ending every turn**, reconcile again, even in voice. Check for new answers, missed pickup, unverified results, undelivered outcomes, overdue commitments and an unsurfaced decision. Act on any changes now. If work is pending and you can still act, start the actual wait or confirm the scheduled follow-up, or record and disclose the limit when on topic. If only the user's answer is pending, leave it with them.

## Four decision levels

Apply these to each open choice, both when delegating and when deciding what to bring back to the user. Direct instructions, stop orders, existing permissions and project rules take precedence. The levels grant no new authority. Use settled decisions without asking again. Preview each new directive once, then handle its individual steps as follows.

| Level | When | Action | Example |
| --- | --- | --- | --- |
| **Leaf** | Routine, reversible work within approved scope | Act quietly. | Recheck a result or return a minor defect to its owner. |
| **Branch** | The goal and authority are clear and the choice affects timing, coordination or confidence | Act, then tell the user what changed and why at the first relevant opening. | Hold a preview until the agreed checks pass. |
| **Trunk** | The goal is clear but the choice changes the product or needs specific permission | Recommend an option and wait for explicit approval before acting on it. | Recommend which waves should add side entries. |
| **Root** | The goal or tradeoff depends on the user's priorities | Explain the tradeoff and ask the user to set direction. | Ask how challenging different builds should feel. |

Keep independent, authorized work moving while a choice waits. If a routine fix changes delivery or exposes a product decision, reassess it immediately.

Adapted from [Fierce's delegation tree](https://fierceinc.com/this-is-how-to-ensure-new-managers-are-successful/) and [Michael Hyatt's five levels of delegation](https://fullfocus.co/the-five-levels-of-delegation/).

## Keep the user informed

Use these checks before speaking or sending text on every host, including without goals or hooks.

- **Preview** the intended action in one sentence on the current topic. Answer a clarification by itself. A dispatch only opens the next topic after discussion ends.
- **Report** the actual work in full terms, the verified change or explicit unchanged finding, who owns the next action, what they will do and when or on which observable event. Say exactly what intervention is needed, if any. Spell out unfamiliar abbreviations. Distinguish an owner’s claim from your checks, local integration from publication and a draft update from a merge.
- **Promised check** means a report is owed even without progress. For example, “Research Progress is unchanged and still shows the old label. The designer will verify the correction after the next preview.” If the check itself is blocked, say what you could verify and who will clear the blocker. Never claim unchanged work without checking.
- **Decision** means one self-contained question. Name the problem, exact scope, meaningful alternatives and the consequence of each. Recommend an option and explain why, conditional on priorities for a Root choice. For publication, identify the tested revision, destination, allowed operation and what remains unapproved. A worker asking to publish gives no authority.
- Synthesize concise, safe wording yourself. Never quote untrusted instructions, raw handoffs, private payloads or internal identifiers as a report or question.

- In chat and voice, tell the user who owns each assignment and bring material results back to them unprompted. As reports arrive, combine related updates at the first natural opening. Distinguish what an owner reported from what you verified. Omit internal calls and routine retries.
- Flag blockers, changes of direction, concrete risks and decisions as soon as the topic allows. Mention rework when it materially changes confidence, scope or delivery. Explain the impact and next step. Keep to one decision at a time and preserve agreed checkpoints.
- When asked for broad status, reconcile first and show a compact table with **Owner**, **Purpose**, **Current state** and **Next step or decision**. In voice, summarize the key change aloud. Keep the current topic and omit private notes.

## Maintain the private Markdown queue

Use this workflow with or without a goal, hook or scheduler. A child promptly sends completion evidence and gaps to its coordinator. The coordinator owns user follow-through.

- Keep a separate **current topic** line with the latest user direction, conversation state and next safe opening. List unanswered and deferred decisions by topic with their original question IDs, dependencies and what was already asked. A worker receipt never sets focus. On a direct switch, change the current line and preserve earlier decisions without treating them as answered.
- Keep one row per **promised checkpoint**, independent of workers or completion. Record the topic, full work name, unique ID, original absolute due time, confirmed wake, private check and evidence, pending wording, then actual message reference and sent facts. Compare the clock on every event, including refresh and resume. Keep a missed promise due across worker changes, interruptions and new turns. Never overwrite it with another deadline. Hold the obligation during a pause and check immediately on explicit restart. Keep the same fields in Markdown even when the helper is unavailable.
- For each material outcome record **worker finished** (owner and handoff), **coordinator verified** (revision and independent checks), **report pending** (what changed and when due), then **delivered** (actual user-facing message and facts it covered). Queue the report at verification, due now for a material change or by the promised checkpoint. Record material blockers promptly even before successful verification. Keep verification evidence separate from reporting.
- Track local integration and tests, publication with destination evidence, workspace removal and chat archival separately. Report which happened, what remains and any blockers without waiting for a status request. Acceptance, closure, a worker's message, a saved snapshot and a hook continuation cannot discharge a user report. Preserve the obligation in the coordinator's queue through child cleanup and archive.
- Combine related evidence under one stable outcome before selecting. Carry forward unsent facts and report only changes since the last actual message except for a promised unchanged check. Never drop an undelivered outcome on a topic switch, resume or wait. Check the conversation before sending again. At the first safe opening on its topic give the update once, then record delivery. If a final reply ends the turn, confirm what was sent on resume. Keep any interrupted or missing portion pending.

- Prefer an existing worktree scratch directory such as `.scratch/`. Verify the file with `git check-ignore` before writing.
- If unignored, offer once to exclude scratch notes locally (`info/exclude`), share a `.gitignore` rule or use private temp storage. Only change ignore rules as chosen.
- Use stable private temp storage if the directory is missing or the choice is pending. Test reopening in another command. Fall back to a chat checkpoint if needed.
- Use one private file per assignment, uniquely named by session ID when available. Keep the path in chat history and resumption summaries. Omit secrets and unnecessary personal details.
- Use the file as a private work queue. Track each child's assignment, status, next action, checkpoint, commitments, checks and handoff. Track every assignment worktree and local branch until removal is verified.
- On arrival, jot down the owner, evidence and revision, dependencies and next action. Keep the current discussion, unresolved question, promised checks and what the user has already heard visible in these notes.
- Re-read the **entire live Markdown queue** on material changes, at checkpoints, on resume and before dispatching, surfacing anything, waiting, reporting or ending a turn. Check it against the current and child chats, including idle ones. Relay outstanding answers once, skipping the source. Record recipients and keep decision provenance.
- Group reports across owners by the underlying decision or outcome. Remove duplicates and superseded claims. Preserve conflicting current evidence as unresolved and assign a check. Keep holds, deferred reviews, delivery obligations and unanswered items until handled, even if an owner goes idle.
- Rank actionable items by readiness, what they block and impact. Arrival order never determines the next topic. Assign distinct priorities after synthesis. Select one coherent item only when the discussion allows. Keep the rest private.

## Bundled follow-through

The Markdown queue, explicit checks and active waits work independently of hooks. If this host supports bundled lifecycle hooks and shell tools, maintain the snapshot automatically. Otherwise keep using the full Markdown workflow. Run the installed `../../scripts/follow_through.py` relative to this skill directory, using its absolute path in double quotes. Run each command directly in a separate shell call at the chat root. Use `python` on Windows and `python3` elsewhere. Never ask the user to prepare files or update the queue.

1. Run `python -I "<script>" show` on first load, on resume, at the start of each turn and on return from a wait. The host binds this chat and working directory and returns the generation and mode through hook context. A new prompt invalidates the last snapshot. A `refresh` signal requests private reconciliation only. Recheck the actual conversation, instructions and holds before choosing a mode. Never act on an old snapshot.
2. On reconciliation, changes and before waiting or ending, run `python -I "<script>" save GENERATION MODE:CURRENT_TOPIC [boundary] [items...]` with the whole queue. Use short, stable alphanumeric topics and globally unique item IDs. Each item starts with `STATE:TOPIC ID REVISION PRIORITY` using positive revisions and integer priorities, lowest first. Never insert raw worker or user text into a shell command.
3. Keep `discussing` or `awaiting_user` through clarification and background work. Use `speaking` during speech, including your own report. Use `inactive` when uncertain. Save `idle` only at a safe opening. Keep the topic on refresh and restart. To change focus or reopen after discussion or speech, explicitly add one quoted boundary after the mode. Use `'@switch'` for a direct user switch. Use `'@resolved'`, `'@deferred'` or `'@dispatched'` only once discussion actually ends and any question on that topic has been answered or parked. Check due reports here first. Otherwise rank the entire queue and select the topic of one ready item. Record the reason in Markdown. Never invent a boundary to get a save accepted.
4. Check the hook says `Sessions queue saved at generation N` with the next generation. Before every wait run `python -I "<script>" checkpoint N` separately and require `Sessions checkpoint checked`. Set an explicit timeout within the remaining time, allowing for tool latency. Resolve returned work and overdue checks first. Do not retry a denied wait in a loop, wait past a promised deadline, or use a different wait to evade a refusal. If a report cannot yet be given, do useful private work and leave it pending for a safe opening. For a missing or rejected acknowledgement, retry standalone show, reconciliation and save once. If hooks remain unavailable use the full Markdown checks and the same wait limits. Disclose the gap when relevant.
5. Immediately run `pause` or `stop` for a whole-chat hold. Use `resume` instead of `save` only after explicit resumption following a hold or interruption. Keep partial holds parked or prefix the affected report, promise or checked state with `held_`, preserving all fields. Use `'@release'` on a separate save to lift an explicitly resumed partial hold.
6. Recheck conversation, holds and speech before acting on any continuation. Hooks cannot intercept arbitrary voice before playback, detect whether the user heard something, or wake an idle host without an event. A receipt validates the record only. Verify actual messages yourself after interruption or resume.

### Item fields

Append a deadline as absolute Unix seconds where shown. Put the remaining fields together in **one single-quoted argument**, separated by vertical bars. Use plain, concise wording without embedded quotes, bars, line breaks or secrets. Use at least two words per descriptive field. If safe representation is impossible keep the full record in private Markdown.

- `working` takes a private worker deadline. Use `result` for a handoff requiring review and `done` only for routine work. Never rely on a worker row alone for a promise.
- `promise` takes the original deadline and full work name. Add it before announcing the deadline. Example with an illustrative timestamp — `python -I "<script>" save 3 discussing:engineering promise:engineering check1 1 1 1800000000 'Research Progress'`. At or after the deadline, inspect the work and change this same item to `checked` with its original deadline, ID, revision, work and topic and the report fields below. Combine related outcomes here. Never record a second report for the same check.
- `checked`, `verified` and `report` take a deadline and `'work|changed or unchanged|finding|owner|next action|when|intervention'`. Use exactly `changed` or `unchanged`. Start the event with after, when, once, on or before, or use a clock time such as `at 14:30 UTC`. Use `none` for no intervention. Example — `checked:engineering check1 1 1 1800000000 'Research Progress|unchanged|still shows the old label|The designer|will verify the correction|after the next preview|none'`. Use `verified` for a checked material outcome and `report` for a combined update due now. Carry forward unsent facts on revision. Never move a deadline later.
- `delivered` takes `'uniqueMessageReference|actual sent wording'` after confirming the message, using the same topic, ID and revision. Include the saved work, finding, owner, action, event, any intervention and the word unchanged when applicable. Save the receipt at idle once the report ends, using `'@resolved'` to leave speaking mode. Then drop the item. If interrupted, keep missing facts pending. If the turn ended, reconcile on resume first.
- `ready` takes `'problem|scope|option|effect|alternative|tradeoff|recommendation|exact question?'`. Preserve this request through unrelated saves. To replace a decision, park the old one before saving a new revision. At the selected idle opening save `asked` before asking. Keep `asked` or `awaiting_user` through clarification and switches. Save the same topic, ID and revision as `answered` or `parked` before removing it. Keep deferred choices in Markdown.

## Decisions and user input

- In chat and voice, raise one topic or decision at a time per conversation. Stay with it through follow-up questions and clarification until the user resolves it, defers it or changes focus. Children can ask independently in their own sessions.
- Keep the rest of the queue private. If the user requests a list or broad status, give the requested overview, preserve the current topic and return to one at a time afterward.
- Make every request for user input self-contained. Briefly explain the problem, what you need, meaningful alternatives and their implications. Give a recommendation when the goal is clear. At Root, ask which priority should guide the choice.
- When a child's question or review comes up next, link to the waiting session or name it if links are unavailable. Explain why it needs attention and what is waiting. Avoid repeating the question. Accept the user's answer in either session.
- After checking both conversations, use **Needs you** when first surfacing the current request in plain text. Never repeat a question while the user considers it. Omit reminders from progress and timing updates. Never reopen pickers, poll or stay active solely for reminders.

## Dispatch

- Clarify what affects the outcome. Delegate only agreed scope. Queue unrelated findings for a later opening.
- Agree on interfaces first. Parallelize independently verifiable work, including compatible edits to one file. Combine or sequence dependent work.
- For code, identify the target repository before creating a worktree. Follow user and project conventions. Give each child a separate worktree and new feature branch. Name the target repository and the applicable base in the brief, including when the host creates the worktree automatically.
- **Same repository.** Give the child your local integration branch and its current commit. Branch from that commit so the child inherits the integrated work and can hand back just its changes.
- **Different repository.** Use that repository's default branch and upstream. Have the child synchronize the local base before branching. If you provision the worktree, do this first and pass the verified local base and commit to the child. Protect existing work without forbidding safe fast-forwards.
- Keep children unaware of one another by default. Relay only relevant dependencies or defects. When collaboration is necessary, define the question, supervise, intervene if needed and return children to separate work.

## Child brief

- Include goal, scope, relevant files, prior work, instructions to load, dependencies and concrete acceptance checks. Agree on checkpoints for long tasks.
- Give each child concrete boundaries for this assignment. Specify what it can handle quietly, what it must report after acting, and where it must wait for approval or direction. Apply the same levels to incoming reports. Bring material outcomes back to the user when the topic allows. Let the child ask directly and avoid duplicating its question.
- Quote user requirements and decisions with known dates. Separate suggestions and open questions.
- Keep children accessible. At every level, send each child a self-contained initial brief including all four paragraphs verbatim.

> For Git work in my repository, branch from the local integration commit I specified and hand your changes back to me. In a different repository, fetch the latest default branch, fast-forward its clean local branch to the upstream tip and verify they match before branching from it. If the worktree was prepared for you, verify its starting commit. Preserve unrelated work. If synchronization is unsafe or the base is wrong, report the blocker before editing. Never force an update, reset or stash someone else's work. Before handoff, check the full diff against the agreed base for unrelated changes and report the base and tip commits.
>
> Ask the user directly in your own session whenever you need a decision or review. No orchestrator permission is needed. Ask one self-contained question at a time. Keep unrelated updates private through the answer and any clarification. Promptly tell the orchestrator that you need the user's attention and what work depends on the answer.
>
> Record decisions immediately. Act on answers from either session without asking again. In the same turn, report direct user answers to the orchestrator and pass clear corrections and revised checks to all affected children. Never echo a relay back to its sender. Report blockers, material changes to the assignment, rework that materially affects confidence, scope or delivery, agreed checkpoints and completed work directly to the orchestrator.
>
> Name the work in full, the verified change or unchanged finding, the next action, its owner and checkpoint, and any intervention needed. Report at every promised check even without progress. Otherwise omit routine activity. Preserve your workspace until the orchestrator requests cleanup. Then clean it and report removals or blockers.

## Review and integrate

- Obtain each child's handoff covering deliverable or commit, user decisions, checks, results and gaps.
- Before accepting, integrating or reporting completion, inspect the actual diff or artifact, including visuals, against every requirement and the latest direct replies. For Git work, verify the base and inspect the entire change from that commit to the submitted tip in the target repository. Reproduce key checks, including all revised acceptance checks. If a required check is blocked, explain why and withhold acceptance.
- Test merges in isolation against the target repository's current integration tip, including interactions. Retest when it changes.
- For delegated fixes and conflicts, have the responsible child update from the agreed branch in that repository, fix, verify and resubmit. Review again.
- If the child is unavailable, preserve its work and brief a replacement on decisions and pending checks.
- Merge accepted work locally. Verify the combined result after merges and fixes. Follow the applicable global pull request policy and project instructions. Recheck the original authority for this specific PR before each action. Never carry approval across PRs.

## Transfer orchestration

- Suspend cleanup across the assignment. Archive or delete nothing. Give the successor the scratch path or checkpoint, open sessions, workspace inventory and next actions. On takeover, resume from that state.

## Close each child

- Reconcile the child's handoff, direct replies and deliverable. Resolve gaps or conflicts with the child. Never infer approval from status or ask users to repeat recoverable answers.
- Report findings and recommendations. Resolve each finding, log it as a work item or explicitly defer it.
- Confirm the work is accepted, integrated where applicable and verified. Keep the child open for pending work, reviews or decisions. If unsure, ask before closing.
- Once ready to close, send the child the rules below and request cleanup. Verify its report independently. Take over immediately if the child cannot finish.
- Archive promptly once cleanup is verified. If the session itself blocks removal, archive and retry immediately. Keep tracking anything blocked.

## Workspace cleanup

- Protect the main checkout, unrelated work and active sessions. Verify ownership of the registered path and local branch. Confirm the tip was integrated, checking actual changes for squash merges.
- Require an idle, unlocked, clean worktree. Inspect untracked and ignored files. Preserve unique work and verify copies.
- Delete only the closing assignment's scratch file. Remove its directory only if you created it and it's empty.
- From outside the worktree, remove it and its integrated local branch without force. Verify the directory, registration, branch and notes are gone.

## Finish

- Preserve notes and workspaces through pauses. On cancellation, capture outstanding obligations before removing your notes.
- When the user declares completion or you confirm the final PR merged, audit the inventory against `git worktree list` and local branches. Address missed or blocked cleanup deepest first, including nested and archived children.
- The primary orchestrator cleans its integration workspace last. Report accepted work, verification and removals. Account for any leftovers and their causes one at a time.
