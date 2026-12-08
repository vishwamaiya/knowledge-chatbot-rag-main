# REQ-027: Visitor can ask follow-up questions that resolve against earlier turns

Decision: DEC-060 · Feature: FEAT-723 · Project: knowledge-chatbot

## Purpose
A visitor asks a follow-up and it is understood in the context of the earlier turns of the same visit, while the history sent to the model stays capped (source: functional_requirements.md, sections 4.2 steps 7 and 8, 5 and 9).

## Behaviour

### Follow-ups
- Retrieval uses the recent turns of the session, so a follow-up is searched for what it refers to and not as a fresh, unrelated question. Example: "what are the sample projects" asked right after a question about a specific course is searched and answered for that course.
- The answer is generated from the retrieved extracts, the capped history and the new question.
- A question that does not depend on earlier turns is answered on its own terms.
- Earlier turns say what the visitor means. The facts in the answer still come only from this deployment's documents.

### History cap
- At most the last `max_history_turns` message pairs of the session are sent to the model (default 10). A pair is a visitor message and the bot's reply to it.
- The message being answered is not counted among those pairs.
- The cap applies to every AI call that is given history, including any used to work out what to search for.
- Older pairs drop out of what the model sees. A follow-up that depends only on a dropped turn cannot rely on it.
- The value is the deployment's `max_history_turns`.

### Storage
- All messages stay in the `Message` log. Applying the cap never changes or deletes a stored message.
- A message that failed to get an answer is not stored, so it is not part of the history.

### Memory
- History comes only from the current session. Closing and reopening the widget, reloading the page or returning later starts a new session with no history (REQ-025).

### Unchanged
- Retrieval stays limited to this deployment's current documents, filtered in the database query (REQ-026).
- The sources named are the documents used for this answer (REQ-026).
- `cost` on the assistant message is the total of all AI calls made for that message, including any added to handle follow-ups (REQ-026).

## Acceptance criteria
- [ ] "What are the sample projects", asked right after a question about a specific course, is answered for that course.
- [ ] With more than `max_history_turns` pairs in a session, only the last `max_history_turns` pairs are sent to the model.
- [ ] A deployment with no other value set uses 10 pairs.
- [ ] After the cap applies, every message of the session is still stored, unchanged.
- [ ] No history from another session is ever sent to the model, including after the widget is closed and reopened.
- [ ] A follow-up is answered only from this deployment's documents and names the documents used.
- [ ] Every assistant message's `cost` includes all AI calls made for it.

## Questions
No questions were recorded in KNM.

## Out of scope
- A screen or API field for changing `max_history_turns`.
- When the bot says it does not know, and the relevance threshold (REQ-028).
- Thumbs up and down (REQ-030).
- Rate limiting (REQ-031).
- Memory across visits.
