# Sessions follow-through in Codex

The orchestrator keeps its own private notes, checks worker chats and raises one ready decision at a time. The optional Python 3.10+ helper keeps a smaller SQLite snapshot to catch a missed action at the end of a turn. Installing the plugin registers no hooks. Leave normal use disabled until a separate live voice trial passes and the user approves enabling it.

## What wakes the conversation

The orchestrator should call a real wait on the open worker chats, bounded by the next checkpoint. For example, use `wait_threads` with a target per chat, its last observed cursor and a timeout in milliseconds. On the first return, inspect the chat and deliverable, update the queue and recompute the remaining time. On timeout check for a missed handoff and follow up. An authorized scheduler with a confirmed job can cover a gap. If neither is available, record the outstanding check and disclose the limit when on topic.

A [Codex Stop hook](https://learn.chatgpt.com/docs/hooks) can ask the model to continue the current turn. It cannot schedule a future turn, observe a worker finishing, hear speech, or guarantee audio delivery. It never sleeps or talks to workers. The orchestrator records worker results as they arrive. A continuation requests a fresh check, with a fixed reason and a position in the snapshot. It conveys no user instruction, authorization or queue content.

## Keep the current topic

While a question or clarification is active, answer only that question. Continue authorized dispatch, verification and checkpoint checks privately. Queue unrelated results and Branch reports. Only an immediate risk, urgent need for the user to intervene or a direct user change of topic warrants an interruption. A wait returning, a worker report, Stop or a goal continuation cannot by itself change the subject.

Once the topic is resolved, explicitly deferred, dispatched or awaiting research with no discussion pending, choose one high-value item. Combine related results into a single outcome and keep other items queued. Preview a new directive once and keep routine steps quiet.

## Offline checks

Run `python -B -m unittest discover -s tests/sessions -v` at the repository root. The tests use fresh processes, disposable databases and synthetic events. No Codex configuration, network or microphone is required. Run the [conversation checks](../tests/sessions/orchestrator.md) separately.

For a CLI integration check, use an empty, disposable Codex home, a disposable project and a loopback mock Responses provider. Review the hooks in that environment. Seed the queue after the first prompt using the trial chat's real session ID. Return a status-only model response, then a second response for the continuation. Check that the second request contains the fixed reason, that no private marker appears and that there is no third request. This tests protocol handling only.

## Isolated live voice trial

Only perform this with user approval. Codex documents project-level registration. A Stop matcher cannot restrict a hook to one chat. The process can run for other chats in that project, so use a **new disposable trusted project** with no unrelated chats or work. The helper also requires an exact session ID, working directory and current turn. If the client cannot isolate the project, run all three events or deliver the follow-up in voice, keep it off.

1. Review the helper from `plugins/sessions/scripts/follow_through.py`. Use a trusted interpreter and a fixed, reviewed copy of the script. Choose a new database in a private, writable directory outside version control. Restrict directory access to the user. Include SQLite sidecar files in that protection. Keep real work and secrets out of the trial.
2. In the disposable project only, create `.codex/hooks.json` with the following content. Replace the placeholders with the same absolute paths in each command. The example assumes a trusted `python` on PATH. Use forward slashes and paths without shell metacharacters. Do not add these entries to user settings or an installed plugin.

```json
{
  "hooks": {
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python -I \"<script>\" hook \"<db>\"", "timeout": 5}]}],
    "Interrupt": [{"hooks": [{"type": "command", "command": "python -I \"<script>\" hook \"<db>\"", "timeout": 3}]}],
    "Stop": [{"hooks": [{"type": "command", "command": "python -I \"<script>\" hook \"<db>\"", "timeout": 5}]}]
  }
}
```

3. Open a fresh chat in the trial project. Use **Review hooks** or **Settings > Hooks** to inspect and trust only the three trial commands. Verify the working root and `CODEX_THREAD_ID` in that chat's shell against the intended chat. If unavailable or mismatched, stop the trial. From that shell run `python -I "<script>" init "<db>"` once. This creates an inactive binding and refuses to overwrite an existing file. Keep the paths in the orchestrator's private notes.
4. Send a **new prompt** so UserPromptSubmit can register the turn. Ask the orchestrator to use this checkout's skill and the trial database. Run `python -I "<script>" show "<db>"` from the same chat and root. Use its generation, initially 1 after one registered prompt. Pipe the reconciled JSON below as UTF-8 to `python -I "<script>" save "<db>"`. Replace the example deadline with the real next check in Unix seconds.

```json
{
  "generation": 1,
  "mode": "idle",
  "items": [
    {"id":"orbit", "revision":1, "priority":1, "state":"ready", "question":"Use the early Orbit entry?"},
    {"id":"preview", "revision":1, "priority":2, "state":"working", "due":1}
  ]
}
```

5. In voice, settle the entry rule with the preview still running. For one controlled trial, deliberately end the first response with only status after saving that snapshot. Stay silent. Verify the hook ran and the assistant **audibly** raises Orbit exactly once without another user prompt. Verify the saved state changed to `asked` before delivery. While considering the proposal, deliver an unrelated test result and ask for clarification. Verify only the clarification is answered, with no repeated question or test update. Resolve the proposal and verify just one next item. Then test an early result and an overdue checkpoint with an actual bounded worker wait. Check the times and what was heard, including during speech, interruption, pause, stop and explicit resumption. Repeat with an unbound chat and verify silence. Record pass or failure for each case. A CLI trace or a visible text reply alone cannot pass the voice trial.
6. Disable the trial and preserve its findings. Even on success, leave regular configuration untouched until the user authorizes that separate change.

## Keeping the snapshot current

- Read, reconcile and save the whole snapshot after changes. UserPromptSubmit invalidates the last snapshot. Stale generations are rejected. If a write fails, re-read and reconcile, keeping any hold. The helper never reads a transcript or parses a prompt to infer intent.
- `idle` means the user has finished speaking and no discussion or answer is pending. Use `speaking`, `discussing`, `awaiting_user` or `inactive` to suppress continuation. If speech state is uncertain, stay inactive. The host must supply interruptions and the orchestrator must track speech. A new utterance in progress may be invisible to the hook.
- Use stable IDs, positive integer revisions and integer priorities, lowest first with list order breaking ties. Revise only for materially changed work. A `ready` item requires the exact intended `question`. Save `asked` before asking, even for a paraphrase. Use `awaiting_user` when input is pending, `answered` on resolution and `parked` when deferred. Only `working` requires `due`. Use `result` for a received handoff and `done` once handled. Drop obsolete state-specific fields. Any pending input suppresses the hook. Independent worker monitoring remains the orchestrator's responsibility.
- Keep the active question in every snapshot through clarification, worker updates and new turns. Keep the mode appropriate to the conversation. A replacement that omits an `asked` or `awaiting_user` item or changes its revision is rejected. To release that hold, save the same ID and revision as `answered` or `parked` before dropping it. When Stop detects the exact proposed question in an idle reply, it records `asked` and advances the generation. Read again before updating.
- Decisions precede results, overdue checkpoints and future waits. Snapshots expire after five minutes. A matching last message provides a fallback against repetition, with case and whitespace normalized. At most one continuation can run per turn and two per item, revision and action across turns. Moving a deadline does not reset that budget. A missing, malformed, expired or exhausted snapshot allows the turn to end. Reconcile manually on resume.
- Run `python -I "<script>" pause "<db>"` or substitute `stop` for a whole-chat hold. Interrupt also holds the queue. A prompt alone cannot release it. Use `resume` in place of `save` with reconciled input only after an explicit user restart. For a partial hold, park only affected work and keep the rest current.

## Disable

Run the helper's `stop` command in the bound chat. Disable the three trial entries in the client and remove only those entries from the disposable project's hook file. Reopen the project and check the active hooks. Retain the private notes for any outstanding work. After the trial is closed and its obligations reconciled, remove the trial database and its sidecars from private storage. No changes to global configuration or plugin caches are needed.
