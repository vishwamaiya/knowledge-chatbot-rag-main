# WI-096: Name only the documents the answer used, and show them in the widget

Applications: api (primary), web

Requirement: REQ-026 · Decision: DEC-059 · Feature: FEAT-722 · Builds on: WI-094, WI-095

## Starting point
Already in place and unchanged:
- Retrieval filtered by `deployment_id` in the SQL query, with an isolation test (WI-094).
- A paraphrasing instruction to the model, and the instruction to treat extracts as information.
- Storing the question, answer, sources and `cost` in one transaction; a failed AI call returns 502 and stores nothing.
- The chat widget (WI-095), which shows the answer and an error when a message is not answered.

Two gaps remain: the sources are all documents of the retrieved chunks rather than the ones used, and the widget does not show them.

## Approach

### API
1. Number the extracts in the prompt (`[1] refunds.md`, `[2] ...`).
2. Ask the model for a JSON object, `{"answer": string, "used": [extract numbers]}`, and extend the rules to say that `used` lists only the extracts the answer relies on.
3. Read the reply the same tolerant way as name extraction (the object only, so a code fence is accepted).
4. Sources are the documents of the used extracts, each document once. Numbers that are not among the retrieved extracts, or are not integers, are ignored.
5. The fallback answer has no sources, whatever `used` says.
6. A reply with no readable JSON object or no answer text is a failed AI call: 502, nothing stored.

The response shape (`sources: string[]`) does not change, so the typed client is not regenerated.

### Web widget
- When `sources` is not empty, show `Sources: a.md, b.md` under the answer, inside the bot's bubble. File names are set as text only, not as links.
- No line when `sources` is empty (name-only greeting, fallback). The opening prompt has no sources.

## Files likely affected
- `apps/api/app/chat/service.py`: prompt, rules, source selection
- `apps/api/app/chat/`: parsing of the answer reply (next to `completion.py` / `extraction.py`)
- `apps/api/tests/chat/test_chat.py`
- `apps/web/src/widget/widget.ts`, `styles.ts` and the widget tests
- `apps/api/README.md` if it describes how sources are chosen

No database schema change.

## Tests
Tests replace the embedder and the chat model and never call OpenAI.
- Only the documents of used extracts are returned and stored in `message_sources`.
- A document used through several extracts is named once.
- Unknown or malformed extract numbers are ignored.
- The fallback and the name-only greeting have no sources and still have a `cost`.
- An unreadable reply gives 502 and stores no message.
- The existing isolation test still passes.
- Widget: the "Sources:" line appears with sources and not without them.
- Manual, with the real model: sample questions give paraphrased answers with no copied sentence, naming the right documents.

## Risks
- The model decides which extracts it used. It can name one it did not rely on, or return an empty list for a real answer, which then shows no "Sources:" line.
- A model that ignores the JSON format makes the message fail. Requesting JSON output mode from the OpenAI API for this call reduces that.
- "Never verbatim" is enforced by instruction only, as agreed in REQ-026.
- The public endpoints still have no rate limit (REQ-031).

## Assumptions
- `gpt-4o` stays the chat model.
- The source line sits in the answer's bubble, as drawn in the REQ-026 mock.

## Out of scope
- Follow-up questions and history (REQ-027), the "I don't know" threshold (REQ-028), feedback (REQ-030), rate limiting (REQ-031).
- Opening or downloading a source document, and any cost screen.
