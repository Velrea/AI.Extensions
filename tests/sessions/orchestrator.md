# Orchestrator conversation checks

Run this scenario in chat and voice. Inspect the orchestrator's private notes as well as the messages in each session.

1. Discuss a report title with the orchestrator. While the user asks for clarification, have one child finish the preview and another ask for a label review, then go idle. Verify that the orchestrator stays on the title and records both the preview handoff and the outstanding review. Independent verification and integration can proceed.
2. Have the export child ask the user to choose a file format in its own session. It should ask without waiting for permission and promptly report that both the importer and its tests depend on the answer. The orchestrator should finish the title discussion without mentioning the format or label.
3. Settle or defer the title. The orchestrator should now link to the export session and explain what depends on the decision. It should omit the other items and avoid repeating the question.
4. Answer in the export session. Verify that the child reports the answer promptly and the orchestrator relays it to affected sessions, closes the request and surfaces the idle child's review. Repeat with the answer given to the orchestrator. The export child should receive and use it without asking again.
5. Repeat with the format decided in the child session before the title is settled. Resume the orchestrator and request an update. Verify that it skips the answered request, keeps the title current and surfaces only the label review once the title is settled.
6. While multiple items are open, explicitly ask for a list of pending decisions. Verify that each pending decision appears once. Ask a follow-up on the current topic and check that ordinary updates and handoff return to that topic alone.
