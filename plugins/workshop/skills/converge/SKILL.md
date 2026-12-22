---
name: converge
description: "Settles a choice with the user through rounds of options."
when_to_use: "The user asks for options, variations, or alternatives to choose among, or work reaches a choice between things that can be shown."
argument-hint: "[what to converge on]"
---

Help the user choose by showing options, never by asking in the abstract.

## Options

Offer three unless the user or the calling skill names another count, up to five. Each option is the whole thing at the fidelity the user will judge it at, never a description of it: an image or screenshot for something visual, text in the conversation for prose, a file for a page or a document. Use a question tool only if available and every option fits in its preview. Otherwise show the options and ask in chat.

## Rounds

Spread the first round across the range of what is possible, so the user's reactions show which facets matter. Each later round keeps what the user liked, drops what they refused, and varies only what is still open.

After each set, ask the user to pick one or to say what they like and dislike about each. A pick that asks for a change is feedback, and the next set is built from that option. When a set taught you nothing new, name what you still cannot tell and ask it alongside the next set. Only the user ends the rounds, by picking or by stopping.
