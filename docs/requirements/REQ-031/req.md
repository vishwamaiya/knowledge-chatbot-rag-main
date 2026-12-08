# REQ-031: Visitor gets a friendly wait message when over the rate limit

Decision: DEC-064 · Feature: FEAT-727 · Project: knowledge-chatbot

## Purpose
The chat endpoint is public, anonymous and costs money on every message. A per-session message limit protects it from abuse, and a visitor who hits the limit is told kindly to wait (source: DEC-064; functional_requirements.md, sections 4.2 step 10 and 6).

## Behaviour

### The limit
- Each chat session may have at most `rate_limit_per_minute` messages accepted in any 60 seconds. The value comes from the session's deployment (default 10).
- The 60 seconds roll: a message is refused if the session already had `rate_limit_per_minute` messages accepted in the 60 seconds before it.
- Only visitor messages count, including one that gives only a name. The opening prompt, starting a session and rating an answer do not count.
- A refused message does not count towards the limit, so trying again does not lengthen the wait.
- Each session is counted on its own. One visitor reaching the limit does not affect another session or another deployment.
- Closing and reopening the widget, or reloading the page, starts a new session (REQ-025) with its own count.

### Over the limit
- The API answers HTTP 429.
- A refused message is not stored in the `Message` log, gets no assistant reply, is not sent to the AI and adds no cost.
- The widget shows: "You're sending messages quickly. Please wait a moment and try again."
- The refused text stays in the message box. The widget does not resend it by itself; the visitor presses Send again.
- The conversation shown so far stays as it is, and the session continues.
- Once fewer than `rate_limit_per_minute` messages were accepted in the last 60 seconds, the next message is answered as usual and the wait message is no longer shown.

## Acceptance criteria
- [ ] With the default of 10, the first 10 messages of a session within 60 seconds are answered.
- [ ] The 11th within those 60 seconds returns HTTP 429.
- [ ] The limit applied is the deployment's `rate_limit_per_minute`.
- [ ] A refused message is not stored, calls no AI and adds no cost.
- [ ] Refused attempts do not delay when the next message is accepted.
- [ ] 60 seconds after the oldest counted message, one more message is accepted.
- [ ] The widget shows "You're sending messages quickly. Please wait a moment and try again." and keeps the typed text in the box.
- [ ] A session at its limit does not affect any other session, in the same deployment or another.
- [ ] Rating an answer is not blocked by the limit.

## Questions
No questions were recorded in KNM. Three points were answered by the user while finalizing:

| Question | Answer |
|---|---|
| How is the minute counted? | A rolling 60 seconds. Refused messages do not count. |
| What happens to the refused text? | It stays in the message box and the visitor presses Send again. It is not stored or sent to the AI. |
| What does the wait message say? | Fixed text: "You're sending messages quickly. Please wait a moment and try again." |

## Out of scope
- IP-level throttling, CAPTCHA and other stronger abuse prevention, including limiting how often new sessions are started.
- A screen or API field for changing `rate_limit_per_minute`.
- A countdown or automatic resend.
