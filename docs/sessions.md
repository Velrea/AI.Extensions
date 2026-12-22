# Sessions

The plugin ships two Markdown skills. Each role works from its own instructions.

- The [orchestrator](../plugins/sessions/skills/orchestrator/SKILL.md) settles each item with the user before dispatch, because workers run unattended and a gap in the brief becomes a guess. Nothing is dispatched without the user's go. It gives related items to one worker, reports on the batch, runs the merge queue and archives finished sessions.
- The [worker](../plugins/sessions/skills/worker/SKILL.md) builds an assignment, gets an independent review and opens one pull request. It takes blocking questions directly to the user and keeps unaffected work moving. It can work alone or split its own assignment as an orchestrator.

Each group of related items gets one pull request, which keeps reviews few without letting one stuck item hold up the whole batch. The orchestrator orders and performs merges because it sees every pull request. Workers rebase because they know their own changes.

Workers list every problem and open question when their pull request or research is ready, before any merge, and the orchestrator passes them all on in the turn the report arrives. The user rarely reads a worker's session, so anything the orchestrator sets aside is lost, and a merge approved without it isn't an informed one.

The four decision levels draw on [Fierce's delegation tree](https://fierceinc.com/this-is-how-to-ensure-new-managers-are-successful/) and [Michael Hyatt's five levels of delegation](https://fullfocus.co/the-five-levels-of-delegation/).

## Operating limits

Use the client's available session, review and messaging controls within the user's permissions. If dispatch, messaging, review or status inspection is unavailable, disclose the specific gap. Workers continue independent authorized work.

The skills cannot wake idle chats or confirm that someone heard an update. Make timed commitments only with an active bounded wait or a confirmed scheduled follow-up. On takeover or upgrade, recover unfinished work, holds and promises from private notes and current chats. Sessions no longer reads or writes a database.

## Portable release

Run `python scripts/package_sessions.py sessions.zip` at the repository root with a fresh output name. The archive contains the Agent Plugins 1.1 manifest, license and both skills. Python is used only to build and test the archive.

## Verification

Run `python -B -m unittest discover -s tests/sessions -v` to check the native plugin contents and portable archive. Use the [conversation scenarios](../tests/sessions/orchestrator.md) to evaluate behavior separately.
