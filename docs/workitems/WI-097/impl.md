# WI-097: Resolve follow-up questions with capped session history

Applications: api (primary)

Requirement: REQ-027 · Decision: DEC-060 · Feature: FEAT-723

## Approach
All changes are in the API's answer path. The widget, the API contract and the database schema do not change (`deployments.max_history_turns` and the `messages` log already exist).

1. **Load capped history.** `_deployment` also returns `max_history_turns`. In `service.answer`, read the newest `2 * max_history_turns` messages of this `session_id` and put them in oldest-first order. This replaces the separate "is this the first message" query: no history means first message. Read it before the commit that precedes the OpenAI calls, so no transaction is open during them.
2. **Work out what is being asked.** When there is history, a new AI call (new module `app/chat/rewrite.py`, same shape as `extraction.py`) turns the new message into a standalone question using the capped history. A message that does not depend on earlier turns comes back unchanged. Earlier turns are treated as data, not instructions. The first message of a session keeps the existing name and question extraction and makes no rewrite call.
3. **Retrieve.** Embed the standalone question and search as today, still filtered to this deployment's current documents. The relevance threshold is unchanged.
4. **Generate.** `answering.answer` also receives the capped history and the visitor's original message. `completion.complete` gains an optional list of earlier turns, sent as `user` and `assistant` messages between the system message and the new user message. The rules state that history says what the visitor means and that facts come only from the numbered extracts.
5. **Cost.** Add the rewrite call's tokens to the assistant message's `cost`, including when the fallback answer is returned.
6. **Failure.** A failed or unreadable rewrite returns 502 `answer-failed`, like the other AI calls, and nothing is stored.

## Files likely affected
- `apps/api/app/chat/service.py`: history query, rewrite step, cost, module docstring (it says earlier turns are not sent).
- `apps/api/app/chat/rewrite.py`: new.
- `apps/api/app/chat/answering.py`: history parameter and rules.
- `apps/api/app/chat/completion.py`: optional earlier turns.
- `apps/api/tests/chat/test_chat.py`: the fakes take history and a rewrite; new tests.
- `apps/api/README.md`: chat behaviour and cost.

## Tests
- A follow-up after a course question is searched with the rewritten, course-specific question and names the documents used.
- With more than `max_history_turns` pairs, both the rewrite and the answer calls get only the newest pairs, in order, without the current message.
- A new deployment uses 10 pairs.
- All messages remain stored and unchanged after the cap applies.
- History from another session is never sent.
- `cost` includes the rewrite, embedding and answer calls.
- A rewrite failure returns 502 and stores nothing.

## Risks
- **Message order.** `created_at` has one-second resolution, both messages of a pair are written together and ids are random UUIDs. Order by `created_at`, then SQLite `rowid`; ordering by `created_at` alone can swap question and reply.
- **Cost and latency.** Every message after the first makes one more `gpt-4o` call, and history adds input tokens to the answer call.
- **Rewrite quality.** A poor rewrite can search for the wrong thing or change a question that stood on its own. Tests use fakes, so the course example also needs a manual check against the real model.
- **Earlier bot replies in history.** The model could repeat a fact from an earlier reply whose document has since been replaced or deleted. The answer rules limit facts to the current extracts, but a prompt cannot guarantee it.

## Assumptions
- A separate rewrite call is how "retrieval uses the recent turns" is met; REQ-027 allows an AI call for working out what to search for.
- Name-only turns are stored pairs and count toward the cap.
- `max_history_turns` is at least 1, as the DB design states. No screen or API field to change it (out of scope).
