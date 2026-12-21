# Sessions

The plugin ships two Markdown skills. Each role works from its own instructions.

- The [orchestrator](../plugins/sessions/skills/orchestrator/SKILL.md) maintains the project inventory. It assigns complete outcomes, resolves dependencies and checks live work when asked for status.
- The [worker](../plugins/sessions/skills/worker/SKILL.md) talks directly to the user, manages its own sub-agents and requests a fresh independent review. A worker can work alone or as part of a coordinated project.

The four decision levels draw on [Fierce's delegation tree](https://fierceinc.com/this-is-how-to-ensure-new-managers-are-successful/) and [Michael Hyatt's five levels of delegation](https://fullfocus.co/the-five-levels-of-delegation/).

## Operating limits

Use the client's available session, review and messaging controls within the user's permissions. If dispatch, messaging, review or status inspection is unavailable, disclose the specific gap. Workers continue independent authorized work.

The skills cannot wake idle chats or confirm that someone heard an update. Make timed commitments only with an active bounded wait or a confirmed scheduled follow-up. On takeover or upgrade, recover unfinished work, holds and promises from private notes and current chats. Sessions no longer reads or writes a database.

## Portable release

Run `python scripts/package_sessions.py sessions.zip` at the repository root with a fresh output name. The archive contains the Agent Plugins 1.1 manifest, license and both skills. Python is used only to build and test the archive.

## Verification

Run `python -B -m unittest discover -s tests/sessions -v` to check the native plugin contents and portable archive. Use the [conversation scenarios](../tests/sessions/orchestrator.md) to evaluate behavior separately.
