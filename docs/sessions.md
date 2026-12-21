# Sessions follow-through in Codex

Installing and enabling Sessions registers four [Codex hooks](https://learn.chatgpt.com/docs/hooks) through the portable manifest's [OpenAI extension](https://developers.openai.com/plugins/build/plugins). Review the commands and bundled script under **Review hooks** in the app or `/hooks` in the CLI. Codex skips untrusted hooks and may require a new review after updates. The plugin needs Python 3.10 or newer with SQLite on PATH as `python` on Windows or `python3` elsewhere. No project configuration or user-managed queue is required.

## From the first turn

1. The orchestrator maintains a private Markdown queue as the full record. It notes owner, evidence, dependencies and next action on arrival. Before dispatch, at checkpoints, on material changes or resume, and before speaking or waiting, it reads the whole queue. It combines overlapping reports by decision, removes superseded claims, preserves conflicting evidence for verification and retains holds and decision history.
2. On first load the skill runs the installed helper's `show` command. The shell tool gets the chat identity from `CODEX_THREAD_ID`. Its output is a digest of the invocation, chat and directory. The tool writes no files. The bundled PostToolUse handler checks the installed path, arguments and receipt against the event before opening a queue. Only that command can create one, even when UserPromptSubmit ran earlier in the first turn. Other shell commands, subagents and unrelated chats produce no queue updates or continuation.
3. The skill sends the reconciled snapshot through `save`. PostToolUse confirms the generation through Codex context. Each chat and working directory has its own SQLite file in the host's `PLUGIN_DATA`. No raw worker reports belong in commands. Keep questions short and omit secrets because shell invocations can appear in chat history. Hooks resolve the script from `PLUGIN_ROOT`, with a PowerShell override for Windows. Host tool approvals still apply. A missing acknowledgement means the snapshot is unconfirmed. Continue using Markdown and active waits.
4. UserPromptSubmit invalidates the previous snapshot. Interrupt holds the queue. Stop uses only a fresh, idle snapshot for this turn. The skill saves a hold on pause or stop and only resumes on explicit instruction. Disable the hooks through the host's hook controls or disable the plugin to stop all automatic follow-through.

## What wakes the conversation

The orchestrator should call a real wait on the open worker chats, bounded by the next checkpoint. For example, use `wait_threads` with a target per chat, its last observed cursor and a timeout in milliseconds. On the first return, inspect the chat and deliverable, update the queue and recompute the remaining time. On timeout check for a missed handoff and follow up. An authorized scheduler with a confirmed job can cover a gap. If neither is available, record the outstanding check and disclose the limit when on topic.

A [Codex Stop hook](https://learn.chatgpt.com/docs/hooks) can ask the model to continue the current turn. It cannot schedule a future turn, observe a worker finishing, hear speech, or guarantee audio delivery. It never sleeps or talks to workers. The orchestrator records worker results as they arrive. A continuation requests a fresh check, with a fixed reason and a position in the snapshot. It conveys no user instruction, authorization or queue content.

## Keep the current topic

While a question or clarification is active, answer only that question. Continue authorized dispatch, verification and checkpoint checks privately. Queue unrelated results and Branch reports. Only an immediate risk, urgent need for the user to intervene or a direct user change of topic warrants an interruption. A wait returning, a worker report, Stop or a goal continuation cannot by itself change the subject.

Once the topic is resolved, explicitly deferred, dispatched or awaiting research with no discussion pending, choose one high-value item. Combine related results into a single outcome and keep other items queued. Preview a new directive once and keep routine steps quiet.

## Offline checks

Run `python -B -m unittest discover -s tests/sessions -v` at the repository root. The tests use fresh processes, disposable databases and synthetic events. No Codex configuration, network or microphone is required. Run the [conversation checks](../tests/sessions/orchestrator.md) separately.

## Packaged plugin checks

Use a temporary, empty `CODEX_HOME`, an isolated project and a loopback mock Responses provider for developer testing. From that home add the local repository with `codex plugin marketplace add <checkout>` and install with `codex plugin add sessions@ai-extensions --json`. Verify that the installed copy includes the skill, command script and hook file. Use a path with spaces. Check the registered plugin source and review the exact four definitions before enabling them in the test home. Keep the user's configuration and cache untouched.

- With hooks untrusted, exercise `show` and check that no queue or continuation appears. After review, run an unrelated chat and check again.
- Have the mock request the installed skill's `show` and `save` commands through the real shell tool on the first turn. Confirm generation zero then one. Include one ready decision and return only a status reply. Check for one blocked Stop, one fixed continuation and one completed Stop. Confirm the feedback contains no question or report text.
- Repeat with pending input and an unrelated result, then with an explicit stop. Each must finish without a continuation. Recheck a separate chat against the same project. Verify distinct queue files under plugin data.
- CLI event delivery cannot establish audible behavior. During ordinary live voice use, check whether the next decision is heard once at a natural opening and whether unrelated reports stay quiet during clarification.

## Snapshot semantics

- Read, reconcile and save the whole snapshot after changes. UserPromptSubmit invalidates the last snapshot. Stale generations are rejected. If a write fails, re-read and reconcile, keeping any hold. The helper never reads a transcript or parses a prompt to infer intent.
- `idle` means the user has finished speaking and no discussion or answer is pending. Use `speaking`, `discussing`, `awaiting_user` or `inactive` to suppress continuation. If speech state is uncertain, stay inactive. The host must supply interruptions and the orchestrator must track speech. A new utterance in progress may be invisible to the hook.
- Use stable IDs, positive integer revisions and integer priorities, lowest first. Assign ranks by readiness, blockers and impact. Stable IDs break ties independently of arrival order. Revise only for materially changed work. A `ready` item requires the exact intended `question`. Save `asked` before asking, even for a paraphrase. Use `awaiting_user` when input is pending, `answered` on resolution and `parked` when deferred. Only `working` requires `due`. Use `result` for a received handoff and `done` once handled. Drop obsolete state-specific fields. Any pending input suppresses the hook. Independent worker monitoring remains the orchestrator's responsibility.
- Keep the active question in every snapshot through clarification, worker updates and new turns. Keep the mode appropriate to the conversation. A replacement that omits an `asked` or `awaiting_user` item or changes its revision is rejected. To release that hold, save the same ID and revision as `answered` or `parked` before dropping it. When Stop detects the exact proposed question in an idle reply, it records `asked` and advances the generation. Read again before updating.
- Decisions precede results, overdue checkpoints and future waits. Snapshots expire after five minutes. A matching last message provides a fallback against repetition, with case and whitespace normalized. At most one continuation can run per turn and two per item, revision and action across turns. Moving a deadline does not reset that budget. A missing, malformed, expired or exhausted snapshot allows the turn to end. Reconcile manually on resume.
- Use `pause` or `stop` for a whole-chat hold and `resume` with a reconciled snapshot after explicit resumption. For a partial hold park only affected work. See the [orchestrator skill](../plugins/sessions/skills/orchestrator/SKILL.md) for the command format.
