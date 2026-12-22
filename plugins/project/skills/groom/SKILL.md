---
name: groom
description: "Use before a feature, fix, or refactor to keep documents, decisions, ideas, and work items aligned with the code, or when asked to groom the repository."
when_to_use: "Before editing code, tests, or configuration for a feature, a fix, or a refactor, even when nobody mentions documentation, or the user asks to groom the repository."
---

Grooming keeps documents, decision records, ideas, and work items true to the code: it finds what has drifted, what is missing, and what is dead.

Before judging anything, in a partial or a full groom, load `project:document`, `project:decide`, `project:idea`, and `project:work`, and judge against their rules.

## What it finds

- Anything that breaks the rules of those four skills, or a deviation `AGENTS.md` records.
- Front matter, fields, or folders that neither those four skills nor `AGENTS.md` define.
- A document that no longer matches the code it describes.
- A document describing code that does not exist. Move its content into the work item that will build it, or delete it if nothing will.
- A major system or component with no document.
- README or AGENTS.md out of date, or an AGENTS.md line an agent would not need.
- A major decision made in a merged pull request with no record.
- A decision record whose premise no longer holds.
- An idea already built or no longer relevant.
- A work item already done.
- A link that no longer resolves, including a link to code.

Missing code is not a finding in itself: a repository with work items and no code yet is in a valid state.

## Partial groom

While work changes an area, keep what belongs to it in step with the code: the documents named for the area or linking to its code, and the decisions, ideas, and work items that name it. The work is not complete until they match. Do it inline, without dispatching an agent.

Suggest a full groom when the changes since the last one add, remove, or reshape a major system or component.

## Full groom

Dispatch agents only when the repository is too big to read in one pass and the client permits delegation. Then dispatch one agent per area of the system, on the strongest available model. Each checks its area for everything above, reports, and changes nothing. If delegation is unavailable, check each area in turn. Check each finding against the code before acting on it.

The commit that applies a full groom carries a `Groomed:` line in its message. The next full groom starts from the last commit that has one.

## Reporting

Prepare corrections for what is clearly wrong without asking. When content moves out of a document being deleted, carry over every part. Drop only what is wrong, and list each drop with its reason. Ask only about a call close to the line. Tell the user what changed and what needs their call, as numbered one-liners of ten words or fewer and nothing more. Give details only when the user asks for one by number.
