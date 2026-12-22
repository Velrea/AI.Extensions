# Sessions

The plugin ships two Markdown skills and a small hook script. Each role works from its own instructions.

- The [orchestrator](../plugins/sessions/skills/orchestrator/SKILL.md) settles each item with the user before dispatch, because workers run unattended and a gap in the brief becomes a guess. Nothing is dispatched without the user's go. It gives related items to one worker, reports on the batch, runs the merge queue and archives finished sessions.
- The [worker](../plugins/sessions/skills/worker/SKILL.md) builds an assignment, gets an independent review and opens one pull request. It takes blocking questions directly to the user and keeps unaffected work moving. It can work alone or split its own assignment as an orchestrator.

Each group of related items gets one pull request, which keeps reviews few without letting one stuck item hold up the whole batch. The orchestrator orders and performs merges because it sees every pull request. Workers rebase because they know their own changes.

Workers list every problem and open question when their pull request or research is ready, before any merge, and the orchestrator queues them all. The user rarely reads a worker's session, so anything the orchestrator drops is lost, and a merge approved without it isn't an informed one.

The four decision levels draw on [Fierce's delegation tree](https://fierceinc.com/this-is-how-to-ensure-new-managers-are-successful/) and [Michael Hyatt's five levels of delegation](https://fullfocus.co/the-five-levels-of-delegation/).

## Queue and hooks

Several workers can report while the user is considering one question. Raising each report as it arrives floods them, above all in voice. The orchestrator adds the news to a queue instead and brings up one item after each answer.

The queue is a text file the orchestrator writes, `.sessions/<session id>/queue.md`, in the folder its session was opened in. Creating it is what makes a session an orchestrator to the hooks. In any other session they exit at once and write nothing. An item is either waiting or handled. The skill decides what matters most and when to speak. The hooks only make sure nothing is missing.

`.sessions/.gitignore` contains `*`, so Git skips the whole folder without a change to the project's own ignore file. The skill writes it before the queue, because a commit could come before the first hook runs. The hooks add it if it's missing, or replace it if Git can't read the `*`, as when Windows PowerShell saves it as UTF-16.

The hooks look for the queue in `CLAUDE_PROJECT_DIR`, which Claude Code sets, then in the current directory and each folder above it up to the top of the worktree. Outside a Git repository they don't look above the current directory. In a folder they can't write to, they save nothing, and the orchestrator tells the user once and keeps the list in its notes.

Queues don't pile up. In a worktree, the queue goes when the worktree is removed. Elsewhere, the first hook to run for a new orchestrator deletes the queues of other sessions that nobody has touched for 30 days. It deletes only folders in `.sessions` that hold nothing but `queue.md` and `inbox.jsonl`, and it never follows a link. If you reopen an archived orchestrator, its queue may be gone.

| Event | What [the script](../plugins/sessions/scripts/queue_hook.py) does |
| --- | --- |
| `UserPromptSubmit` | Saves each worker message in the prompt to `inbox.jsonl`, word for word and numbered. If a note is attached to the user's own words, only the note is saved. |
| `PostToolUse` on `wait_threads`, Codex only | Saves the last message of each worker turn that has finished. |
| `Stop` | In Claude Code, first saves any worker message in the transcript that isn't in the inbox, such as one that arrived mid-turn. Then, if a number is missing from the queue, asks once per turn for it to be listed. |
| `SessionStart` on compact and resume | Returns the waiting items and any missing numbers. |

A sent message counts when its sender is on the queue's `Workers:` line, or always when none is listed. Workers stay listed after their sessions are archived, so a last message isn't lost. In Claude Code, adding a worker late still recovers its earlier messages at the next `Stop`. The app's notes about sessions this one started always count.

The hooks leave out sub-agent results and background task notices, because those don't come from a session. The orchestrator reads and queues them itself.

A hook that fails lets the session continue. These gaps remain:

- A message that arrives in a turn the user interrupts is saved at the next `Stop`, compact or resume.
- The Claude desktop app can shorten its note that a session finished. The inbox holds what the note said, and the orchestrator opens the session for the rest.
- Worker messages are found by their tags, which both apps put at the start of a line. If a message has a stray closing tag on a line of its own, the inbox loses the text after it. If the closing tag is missing, the text after the message is saved with it.
- In Codex, or outside a Git repository, a session whose current directory moves out of the folder it was opened in loses its hooks until it returns. A Git submodule counts as its own worktree.
- On Linux, a message that arrives in the turn that creates the queue can be missed if the queue is edited again before that turn ends.
- `Stop` recovery reads the Claude Code transcript, whose format isn't documented. Clearing or forking a session starts a new id without a queue.

The script needs Python 3.9 or newer, as `python` on Windows and `python3` elsewhere. In Claude Code on Windows it also needs Git Bash.

### Turn the hooks off

- **One session:** delete its `queue.md`.
- **Codex:** turn off each Sessions hook in `/hooks`, or under **Settings > Hooks** in the desktop app.
- **Claude Code:** there is no switch for one plugin's hooks. Disable the plugin, or set `"disableAllHooks": true` in your settings to stop every hook.

The skill still works without them. Delete the project's `.sessions` folder to remove the saved messages.

## Operating limits

Use the client's available session, review and messaging controls within the user's permissions. If dispatch, messaging, review or status inspection is unavailable, disclose the specific gap. Workers continue independent authorized work.

The skills cannot wake idle chats or confirm that someone heard an update. Make timed commitments only with an active bounded wait or a confirmed scheduled follow-up. On takeover or upgrade, recover unfinished work, holds and promises from private notes and current chats. Sessions no longer reads or writes a database.

## Portable release

Run `python scripts/package_sessions.py sessions.zip` at the repository root with a fresh output name. The archive contains the Agent Plugins 1.1 manifest, license and both skills. It leaves out the hooks, which use the Claude Code and Codex formats, so the orchestrator keeps the queue from its instructions alone.

Sessions keeps its Codex manifest in `.codex-plugin/plugin.json`. Codex CLI 0.167.0-alpha.3.2 loads no hooks from a plugin that has a `plugin.json` at its root.

## Verification

Run `python -B -m unittest discover -s tests/sessions -v` to check the native plugin contents, the portable archive and the hook script. Use the [conversation scenarios](../tests/sessions/orchestrator.md) to evaluate behavior separately.
