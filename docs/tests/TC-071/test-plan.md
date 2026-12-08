# TC-071: A session over the rate limit is refused and asked to wait

Requirement: REQ-031 · Work item: WI-102 · Project: knowledge-chatbot

## Scope
A chat session has at most `rate_limit_per_minute` messages (default 10) accepted in any 60 seconds. A message over the limit gets HTTP 429, costs nothing, and the widget asks the visitor to wait.

"Wait message" below means the exact text `You're sending messages quickly. Please wait a moment and try again.`

## Setup
- Automated scenarios (A, W): API tests with faked AI calls, and widget tests with a faked server.
- Live scenarios (L): the deployed widget and API on Turso, with `migrations/0002_db_design.sql` applied first, and the real OpenAI models.
- No screen or API field changes the limit. To use another value, change `rate_limit_per_minute` of the deployment in the database.

## Automated scenarios: API

| ID | Steps | Expected |
|----|-------|----------|
| A1 | Start a session with the default limit and send 10 messages within 60 seconds. | All 10 are answered. |
| A2 | Send an 11th within those 60 seconds. | HTTP 429 with `{"error": "rate-limited"}`. |
| A3 | Check what A2 left behind. | No new message is stored, no AI call is made, and the refused message is not counted. |
| A4 | Set the limit to 2 and send two messages. Make the first 59 seconds old and try three times. | All three get 429. |
| A5 | Then make the first message 61 seconds old and send twice. | The first is answered, so the refusals did not lengthen the wait. The second gets 429. |
| A6 | With a limit of 1, reach the limit, then send in a new session of the same deployment and in another company's deployment. | Both are answered. |
| A7 | With the session of A6 still at its limit, rate its reply. | HTTP 204. |
| A8 | With a limit of 1, send a message while the AI fails, then send again. | 502, then 429: a message that was let through counts. |
| A9 | With a limit of 3, send 8 messages of one session at the same time. | Exactly 3 are answered and 5 get 429. |

All are in `apps/api/tests/chat/test_chat.py`:
- A1 to A3: `test_the_eleventh_message_in_a_minute_is_refused_without_cost`
- A4 and A5: `test_one_more_is_accepted_once_the_oldest_is_a_minute_old`
- A6 and A7: `test_a_limit_affects_only_its_own_session_and_not_rating`
- A8: `test_a_message_that_could_not_be_answered_still_counts`
- A9: `test_parallel_messages_do_not_pass_the_limit`

## Automated scenarios: widget

| ID | Steps | Expected |
|----|-------|----------|
| W1 | Get one answer, then send a message the server refuses with 429. | The wait message shows. The refused text is in the box, Send is enabled, and the earlier messages remain. |
| W2 | Check the requests made after W1. | The widget has not resent the message by itself. |
| W3 | Press Send again and let the server answer. | The wait message is cleared and the answer is shown. |

W1 to W3 are the test `asks the visitor to wait on 429, keeps the text and the conversation, and clears the message on the next send` in `apps/web/tests/widget/widget.test.tsx`.

## Live scenarios

| ID | Steps | Expected |
|----|-------|----------|
| L1 | Open the widget and send 10 messages within 60 seconds; make the first one only a name. | All 10 are answered. The opening prompt did not count. |
| L2 | Send an 11th. | The wait message shows, the text stays in the box, and the conversation stays. |
| L3 | Rate an earlier answer. | The rating is saved. |
| L4 | Wait until 60 seconds after the first message and press Send. | The message is answered and the wait message is gone. |
| L5 | Reach the limit again, then close and reopen the widget and send a message. | The new session answers it. |
| L6 | Look at the stored messages of the session from L1 to L4. | The refused attempt is not there. |
| L7 | Set the deployment's limit to 3, start a new session and send 4 messages. | The 4th is refused. Restore the limit afterwards. |
| L8 | With a limit of 3, send 8 requests for one new session to the API at the same time. | Exactly 3 are answered and 5 get 429, also when more than one instance serves them. |

## Pass criteria
All scenarios pass. A refused message that is stored, reaches the AI or adds cost is a failure.

## Not covered
IP-level throttling, CAPTCHA, limiting how often new sessions are started, a countdown or automatic resend (out of scope in REQ-031), and cleanup of old `accepted_messages` rows.
