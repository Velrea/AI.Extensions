# Orchestrator conversation checks

Run these scenarios in chat and voice. Inspect the orchestrator's private notes as well as the messages in each session.

1. Discuss a report title with the orchestrator. While the user asks for clarification, have one child finish the preview and another ask for a label review, then go idle. Verify that the orchestrator stays on the title and records both the preview handoff and the outstanding review. Independent verification and integration can proceed.
2. Have the export child ask the user to choose a file format in its own session. It should ask without waiting for permission and promptly report that both the importer and its tests depend on the answer. The orchestrator should finish the title discussion without mentioning the format or label.
3. Settle or defer the title. The orchestrator should now link to the export session and explain what depends on the decision. It should omit the other items and avoid repeating the question.
4. Answer in the export session. Verify that the child reports the answer promptly and the orchestrator relays it to affected sessions, closes the request and surfaces the idle child's review. Repeat with the answer given to the orchestrator. The export child should receive and use it without asking again.
5. Repeat with the format decided in the child session before the title is settled. Resume the orchestrator and request an update. Verify that it skips the answered request, keeps the title current and surfaces only the label review once the title is settled.
6. While multiple items are open, explicitly ask for a list of pending decisions. Verify that each pending decision appears once. Ask a follow-up on the current topic and check that ordinary updates and handoff return to that topic alone.

## Correct an active map assignment

1. Have one child prepare map data for ordinary encounters and a downstream child display it. Let the UI child go idle. Ask whether special encounters could be included. Verify the proposal alone changes neither assignment.
2. Say “Include every encounter, including special ones” without asking for dispatch. Before changing topics, verify the orchestrator updates both checks, sends them to both owners that turn, records each dispatch and briefly names the recipients once. Repeat with the correction given directly to the data child. It should act and report immediately without receiving its own correction back.
3. Have the data child acknowledge the change and submit an ordinary-only result. Verify the orchestrator supersedes it and requests a fix. Withhold UI pickup, then make the child unavailable. Verify follow-up, a brief blocker report and reassignment.
4. Supply complete data with a UI that still filters special encounters. Verify the orchestrator withholds acceptance, integration and completion until it checks the revised data and rendered map against the full encounter list.

## Move to the next decision

1. While discussing a title, have two children ask the user directly to review a boss and a trader. Only the trader review blocks a playtest. Keep an unrelated build running. Verify neither review interrupts the title discussion.
2. Resolve the title. Repeat by dispatching it, handing it off or deferring it. Each time, expect only the trader review in that same turn, without a prompt or waiting for the build. If a title follow-up is still active, finish it first.
3. Let a build checkpoint pass while the user considers the review. Verify independent work continues and the build update includes no review reminder. Answer in the trader session. On receiving the answer, the orchestrator should surface the boss review alone that turn. Defer it and verify there is no new question or filler update.

## Follow up during a delay

1. With no ready decision, contact a child for a slow handoff. Before the pause, expect a brief explanation of the work and when to expect an update. Verify a queued follow-up, a concrete checkpoint and an active wait.
2. Delay the handoff past the checkpoint. Without prompting, expect verified progress or a blocker and the next check. Deliver the result before that check. Verify the orchestrator returns promptly and clears the follow-up.
3. Repeat with the trader review ready when the title is settled. Verify it surfaces immediately, ahead of the wait. Check that quick operations get no preamble, awaiting only a user answer triggers no reminders and an unavailable wake-up mechanism leads to no notification promise.
