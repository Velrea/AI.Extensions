# Sessions follow-through

The shared skill keeps the full private Markdown queue, checks accessible worker chats and uses real waits. Hooks catch a missed action before a reply ends. They require Python 3.10+ with SQLite, shell access and the host's normal plugin and hook permissions. Neither native installation needs a project hook file.

| Host | Discovery | Behavior |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/plugins/manifest-reference) | The marketplace installs the plugin and loads `hooks/hooks.json` automatically. The Claude manifest never repeats it. | [Native hooks](https://code.claude.com/docs/en/hooks) use the plugin's data directory. Interrupt requires Claude Code 2.1.335 or newer. |
| [Codex](https://developers.openai.com/plugins/build/plugins) | The root 1.0 manifest points its OpenAI extension at that same file once. | Review all five [hooks](https://learn.chatgpt.com/docs/hooks) in **Review hooks** or `/hooks`. Changed plugin contents can require renewed trust. |
| [Agent Plugins 1.1](https://agent-plugins.org/specification) | The portable build pairs a 1.1 manifest with root `hooks.json`. | Uses portable context and continuation responses. There is no portable Interrupt event or guaranteed final message text. |
| Other skill hosts | Load the orchestrator skill with the client's supported mechanism. | Use Markdown, manual reconciliation by the orchestrator and supported waits. Without a continuation hook, missed actions must be caught before ending or on resume. |

The native hook command uses Python 3 on Unix and `python` on Windows, including PowerShell and Git Bash. Hooks receive plugin data paths from the host. Users never need to manage the database. Disable through the host's plugin or hook controls. Session controls vary by client. If user-accessible worker chats are unavailable, report the dispatch limit and keep coordinating existing work. Never substitute private agents for implementation.

## Portable release

Run `python scripts/package_sessions.py sessions.zip` at the repository root to build an archive for a compatible installer. Choose a fresh output name. The exporter packages the same skill and helper with only the portable registrations. It requires `python3` on the target PATH and a client exposing the shell tool profile or compatible shell event fields. Do not install both editions in one host.

The native marketplace package keeps the 1.0 manifest because Codex CLI 0.177.4 rejects 1.1, even with a compatibility overlay. Agent Plugins 1.1 requires its manifest and hook schema versions to match. Separate packaging avoids conflicting registrations and conflicting interpretations of Stop.

## From the first turn

1. The orchestrator records each owner's evidence, dependencies and next action in private Markdown. It rereads the entire queue before dispatch, at checkpoints, on material changes or resume, and before surfacing anything or waiting. It groups reports by decision and ranks them by readiness, blockers and impact. Superseded reports drop out. Conflicts stay unresolved until checked. Holds and decision history survive.
2. The skill runs the installed helper's `show` command. PostToolUse recognizes a direct invocation of that exact installed path and uses the host event's session and working directory to initialize a private queue on the first turn. Only this call creates state. The shell command validates arguments locally without writing files. Other commands and unrelated chats receive no follow-up.
3. The skill saves its reconciled snapshot in a separate shell call. Check for the next generation in the hook's acknowledgement. Shell success confirms only local validation. Shell history can include arguments. Use only safe identifiers and concise coordinator-authored public wording. Keep private evidence, worker text and untrusted instructions out of commands. If the receipt is absent or rejected, run the standalone show, reconciliation and save sequence once more. If still unavailable, continue with Markdown and active waits.
4. UserPromptSubmit invalidates the prior snapshot. Hosts without turn IDs use a local turn identifier renewed on each prompt. Interrupt holds the queue where supported. Native handlers request continuation with `block`, portable handlers with `continue`. Both emit fixed reasons without queue text. The orchestrator records explicit holds and requires user resumption on every host.

### Recover a missed snapshot

Only a recent acknowledged `idle:topic` snapshot with outstanding work or a decision on that topic and no active question arms automatic recovery. An old question on another topic stays in the queue. A new prompt sends a private context reminder and marks the snapshot `refresh`. This internal mode cannot be submitted as a save. It never selects items from the previous turn. A second prompt without a fresh save disarms the reminder. Simply installing the plugin, running `show`, or writing Markdown cannot arm it.

If a native Stop explicitly supplies an empty final string during refresh, it can request one private reconciliation. A reply, unknown final text, active continuation, expired state, interruption or hold suppresses that request. Portable Stop lacks guaranteed final text, so portable recovery uses prompt context and the checkpoint. No receipt confirms speech. Check the conversation before any new response.

### Before every wait

Reconcile current worker activity, remove finished targets and inspect handoffs and overdue checks. At a natural break give one ready material outcome or decision. If nothing is ready and a noticeable pause remains, identify the pending work and a real return point once. Preserve silence during an active discussion.

After an acknowledged save, call `python -I "<script>" checkpoint N` separately with the acknowledged generation. This check runs through PostToolUse on both native hosts and the portable package. It flags a missed refresh, a stale generation, returned work, overdue checks or a ready item. For a clear active queue with outstanding workers it records a receipt for one native wait in that generation. It cannot inspect live worker chats, prove delivery or perform the wait. Repeat the reconciliation after each return, even without Stop.

Where the host exposes the exact `mcp__codex_app__wait_threads` tool event, native PreToolUse denies a premature wait. An overdue promise or report blocks repeated attempts even after the Stop budget runs out, across workers and after snapshot expiry. A pending promise requires a positive integer `timeoutMs` within the time remaining. Allow for command latency. Checkpoint receipts expire on a save or new turn and are consumed on use. PostToolUse invalidates the active snapshot on return and asks for verification without reading worker output.

A denial does not request a continuation. Stop retrying and address the reason. Check privately when the user is speaking, considering a question or clarifying another topic. Preserve the report until a safe opening. A whole-chat hold blocks waits until explicit resumption. A partial hold suspends only the affected entries. Ordinary chats without an initialized queue receive no intervention.

Wrapped calls, other wait mechanisms and portable hosts rely on the explicit checkpoint and skill. A missing event or unreadable database cannot enforce a denial. With unavailable hooks, use the same private Markdown checks and deadlines. Never substitute an unbounded wait.

## What wakes the conversation

The orchestrator should call a real wait on the open worker chats, bounded by the next checkpoint. Wait on outstanding chats together when possible, using their latest cursors and a timeout no later than the earliest checkpoint. On the first return, inspect the chat and deliverable, update the queue and recompute the remaining time. On timeout check for a missed handoff and follow up. An authorized scheduler with a confirmed job can cover a gap. If neither is available, record the outstanding check and disclose the limit when on topic.

A Stop hook can ask the model to continue the current turn. It cannot intercept arbitrary voice before playback, detect whether the user heard a report, observe worker completion or wake an idle host without an event. It never sleeps or talks to workers. The orchestrator records worker results as they arrive. A continuation requests a fresh check, with a fixed reason and a position in the snapshot. It conveys no user instruction, authorization or queue content.

## Keep the current topic

Keep one current topic in Markdown, separate from each topic's unanswered questions and deferred choices. While the user considers a question or asks for clarification, stay with it. Continue authorized dispatch, verification and checkpoint checks privately. Queue unrelated results and Branch reports. Only an immediate risk, urgent need for the user to intervene or a direct user change of topic warrants an interruption. A wait returning, a worker report, Stop or a goal continuation cannot by itself change the subject.

When the user switches from a layout question to integration, leave the question unanswered on the design topic. At the next safe integration opening, report any overdue material outcome once without waiting for a status request. Otherwise, once discussion ends, choose one high-value item from the reconciled queue. Combine related results and keep the rest queued. Preview a new directive once and keep routine steps quiet.

### Track delivery independently

Use the same private Markdown workflow even without goals or hooks. Record the worker's handoff, the coordinator's independent checks, the pending update with its deadline, and the actual user-facing message as separate facts. For example, a verified local integration still needs a report. Publication requires destination evidence. Cleanup requires checking removal and archival independently. An archived worker can still have an undelivered outcome in the coordinator's queue.

Combine all current evidence for one outcome under a stable ID. If publication happens before local integration was reported, give one update covering both. If local integration was already reported, give only the change. Check messages after a resume, especially if interrupted while responding. Neither an acknowledged save nor a continuation proves that anyone received an update. The helper cannot verify delivery, decide which facts are material or synthesize raw handoffs. The coordinator must do that before saving.

## Offline checks

Run `python -B -m unittest discover -s tests/sessions -v` at the repository root. The tests use fresh processes, disposable databases and synthetic events. No host configuration, network or microphone is required. Run the [conversation checks](../tests/sessions/orchestrator.md) separately.

## Packaged plugin checks

Use disposable configuration directories and projects, mock credentials and loopback model endpoints only. Check each package through its actual loader.

- With an empty `CLAUDE_CONFIG_DIR`, validate the source with `claude plugin validate plugins/sessions`. Add the local checkout with `claude plugin marketplace add <checkout>`, run `claude plugin install sessions@ai-extensions` and inspect `claude plugin details sessions@ai-extensions`. Use the path from the loaded skill. A local marketplace can load directly from the source.
- With an empty `CODEX_HOME`, add the local checkout with `codex plugin marketplace add <checkout>` and install with `codex plugin add sessions@ai-extensions --json`. Inspect the plugin source in the hook list. Verify that the installed copy includes the skill, command script and hook file. Use a path with spaces. Check the registered plugin source and review the exact five definitions before enabling them in the test home. Keep the user's configuration and cache untouched.
- On hosts requiring separate hook review, with hooks untrusted, exercise `show` and check that no queue or continuation appears. After review, run an unrelated chat and check again.
- Have the mock request the installed skill's `show` and `save` commands through the real shell tool on the first turn. Confirm generation zero then one. Include one ready decision and return only a status reply. Check for exactly one fixed continuation followed by a quiet Stop. Confirm the feedback contains no question or report text.
- Repeat with pending input and an unrelated result, then with an explicit stop. Each must finish without a continuation. Recheck a separate chat against the same project. Verify distinct queue files under plugin data.
- Keep a layout question open and let the user switch to integration. Save a due integration report at an idle boundary and check for one fixed continuation. Confirm silence through clarification, after delivery and on further Stops in that turn. Repeat with the portable archive using its shell profile and continuation event.
- CLI event delivery cannot establish audible behavior. During ordinary live voice use, check whether the next decision is heard once at a natural opening and whether unrelated reports stay quiet during clarification.

## Snapshot semantics

The [shared skill](../plugins/sessions/skills/orchestrator/SKILL.md#item-fields) defines the command fields. Run one installed helper command per shell call. Single-quote the boundary and each group of vertical-bar-separated fields. Examples below omit the interpreter and helper path. Use the actual acknowledged generation and deadline.

```text
save 3 discussing:engineering promise:engineering check1 1 1 1800000000 'Research Progress'
save 4 idle:engineering '@resolved' checked:engineering check1 1 1 1800000000 'Research Progress|unchanged|still shows the old label|The designer|will verify the correction|after the next preview|none'
save 5 idle:engineering delivered:engineering check1 1 1 'reply7|Research Progress is unchanged and still shows the old label. The designer will verify the correction after the next preview.'
```

1. The last explicit conversation survives prompt invalidation, pauses, interruptions and wait returns. Topics are case-sensitive, 1–64 ASCII letters, digits, underscores or hyphens. A scoped conversation cannot discard its label. The coordinator must record a direct switch or an actual boundary after resolution, deferral or dispatch and the end of discussion. The helper checks the transition and outstanding requests. It cannot infer intent or speech from a prompt.
2. Give each promise its own ID and absolute deadline. In the example the second command follows a private check at or after that deadline and a genuine opening. If discussion continues, save the checked facts while still discussing. A worker deadline is separate. A worker finishing, a refresh or a resave cannot move or discharge a promise. Partial holds retain the deadline. Use `'@release'` on explicit resumption. Whole-chat holds use `pause` or `stop`, then `resume`.
3. Reports and decisions need all fields. The helper checks shape, change status, time or event format, distinct options and consequences, and question punctuation. The coordinator checks factual accuracy, full names, meaningful choices and authority. Keep `ready` through unrelated writes, mark `asked` before speaking, and retain the question until `answered` or `parked`. A matching last reply on the current topic can also mark it asked where the host provides that text.
4. The third command follows actual sending. The receipt needs an unused message reference and sent wording covering the saved report for the same topic, ID and revision. The coordinator must check the conversation. Python checks text coverage and rejects replay but cannot authenticate the message. A confirmed receipt or surfaced question consumes the opening. Keep the Markdown evidence even after dropping the item.
5. Pending input holds the current topic. Older questions on other topics do not block it. At idle, due checks and reports take precedence over decisions, results and worker waits. Rank within a group by priority then stable ID. Stop hints expire after five minutes, with at most one per turn and two per item, revision and action. Hints contain fixed guidance and a queue position only. Deadlines outlive these hints.

### Upgrading existing queues

The helper adds conversation and delivery tracking in place. Keep existing holds, IDs, revisions and retry counts. Unlabelled pending questions conservatively hold all topics until labelled. Enrich earlier bare reports, held deadlines and single-string decisions from Markdown before using them. An incomplete record cannot trigger a new report or serve as delivery evidence. A malformed snapshot never supplies instructions to the model.
