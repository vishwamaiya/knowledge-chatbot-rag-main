# WI-102: Rate limit chat messages per session and show a wait message

Applications: api (primary), web

Requirement: REQ-031 · Decision: DEC-064 · Feature: FEAT-727

## Approach

### Counting (api)
- Keep the count in the database. The API runs on Cloud Functions with up to 10 instances (`functions/main.py`), so a count held in memory would not hold the limit.
- Add a table for accepted messages: `id`, `session_id` (foreign key to `chat_sessions`, indexed), `accepted_at` (epoch seconds with fractions). The `messages` table cannot be used: a message is stored there only after it is answered, so messages still being answered would be missed, and `created_at` has whole seconds only.
- In `answer`, after the deployment and session checks (404 as today) and before any OpenAI call, record the acceptance only if the session has fewer than `rate_limit_per_minute` rows in the last 60 seconds. Do the count and the insert in one statement, so that parallel requests cannot both take the last place. Commit at once, so no transaction is open while OpenAI is called.
- If nothing was inserted, raise HTTP 429 with detail `rate-limited`. Nothing is stored, no AI is called, no cost is added.
- `_deployment` also returns `rate_limit_per_minute`.
- Rating, starting a session and the opening prompt are not touched.

### Widget (web)
- Add the exported text `RATE_LIMITED` = "You're sending messages quickly. Please wait a moment and try again."
- In the send handler, show it on status 429. The existing failure path already removes the visitor bubble, puts the text back in the box and enables Send; the next send clears the notice.
- No countdown and no automatic resend.

## Areas and files likely affected
- `docs/project/db_design.md`, `docs/project/db_design_tables.csv`: the new table.
- `apps/api/app/db/schema/` and `apps/api/migrations/`: model and migration, generated from the design (`/knm:implement-db-design`).
- `apps/api/app/chat/service.py`: the check and the 429.
- `apps/api/app/chat/config.py`: the 60 second window.
- `apps/api/app/chat/router.py`: remove the "no rate limit yet" note; declare the 429 response.
- `apps/api/README.md`: the limit and the 429.
- `apps/web/src/widget/widget.ts`: the wait message.
- `apps/web/src/api/schema.d.ts`: regenerate if the API schema changes.
- Tests in `apps/api/tests` and `apps/web/tests`.

## Tests
- api: 10 accepted and the 11th is 429; the deployment's own limit applies; a refused message stores nothing and calls no AI; refusals do not lengthen the wait; one more is accepted 60 seconds after the oldest counted one; other sessions and deployments are unaffected; rating still works at the limit; parallel sends do not exceed the limit.
- web: on 429 the wait message shows, the text stays in the box, earlier messages remain, and the message clears on the next send.

## Risks
- The migration must be applied to the target database before the new API code is deployed, or sending a message fails.
- The accepted-message rows grow with traffic. Rows older than 60 seconds are of no further use; this work item does not add a cleanup job.
- Each message costs one more database write before it is answered.

## Assumptions
- A message that passes the limit counts even if answering it then fails (502): it was accepted and may already have cost money.
- A new table is acceptable for REQ-031, although the DB design does not list one yet.
- Limiting how often new sessions are started stays out of scope, as the requirement says.
