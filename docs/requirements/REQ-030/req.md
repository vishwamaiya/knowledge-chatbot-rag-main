# REQ-030: Visitor can rate an answer with thumbs up or down

Decision: DEC-063 · Feature: FEAT-726 · Project: knowledge-chatbot

## Purpose
A visitor can say whether an assistant answer was good, so that feedback on answers is captured (source: DEC-063, citing section 4.2 step 9 of 01-detailed-functional-requirements.md).

## Behaviour

### Which replies can be rated
- Every assistant message stored in the `Message` log shows a thumbs up and a thumbs down in the widget. This includes the fallback reply "I couldn't find that in our documents." and the greeting that answers a message giving only a name.
- The opening prompt is not a stored message, so it shows no thumbs.
- The visitor's own messages show no thumbs.

### Rating
- Clicking thumbs up saves `up` in `Message.feedback`; clicking thumbs down saves `down`.
- The widget shows which thumb is selected.
- The visitor can switch from one to the other. The new value replaces the old one; a message holds only one value.
- Clicking the thumb that is already selected changes nothing. Once rated, a message cannot go back to no rating.
- A visitor does not have to rate. A message that is not rated keeps `feedback` null.
- Each message is rated on its own.

### Scope of a rating
- A rating applies only to an assistant message of the visitor's current chat session. A request for a visitor message, or for a message of another session or deployment, is refused and changes nothing.
- Closing and reopening the widget starts a new session, so earlier messages and their thumbs are not shown again. The saved values stay in the log.

## Acceptance criteria
- [ ] Each stored assistant message, including the fallback reply, shows a thumbs up and a thumbs down.
- [ ] The opening prompt and the visitor's messages show no thumbs.
- [ ] Clicking one saves `up` or `down` in `Message.feedback` and shows it as selected.
- [ ] The visitor can change the choice; each message holds only one value.
- [ ] Clicking the selected thumb again leaves the value unchanged.
- [ ] A message that is not rated has `feedback` null.
- [ ] A visitor cannot rate a visitor message or a message outside their own session.

## Questions
No questions were recorded in KNM. Two points were answered by the user while finalizing:

| Question | Answer |
|---|---|
| Which bot replies show thumbs? | Answers and the fallback reply: every stored assistant message. The opening prompt is not stored and gets none. |
| What happens on clicking the selected thumb? | It stays selected. The visitor can switch between up and down but cannot clear the rating. |

## Out of scope
- Viewing, reporting on or exporting feedback.
- Written comments with a rating.
- Rate limiting (REQ-031).
