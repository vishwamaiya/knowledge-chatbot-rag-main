# WI-101: Save thumbs up/down feedback on assistant answers

Requirement: REQ-030
Applications: api (primary), web

## Approach

### API
- New public route `POST /chat/sessions/{session_id}/messages/{message_id}/feedback`, body `{"embed_key": "...", "feedback": "up" | "down"}`, reply 204.
  - POST, because the chat CORS middleware allows only POST. The path is under `/chat/sessions/`, so `cors.py` needs no change.
  - `feedback` accepts only `up` or `down`; anything else, including null, is a 422. A rating therefore cannot be cleared.
- The service checks, in this order, and answers 404 `not-found` when any check fails, changing nothing:
  1. the embed key names a live deployment (the existing `_deployment`);
  2. the session belongs to that deployment;
  3. the message belongs to that session and has role `assistant`.
- Then it sets `Messages.feedback` and commits. Sending the same value again is harmless.
- No schema change or migration: `messages.feedback` exists. The "up, down or null" and "assistant only" rules are not database constraints, so the route enforces them.

### Web widget
- Every reply from the send-message call gets a thumbs up and a thumbs down under its bubble, using `message_id` from the reply. This covers the fallback reply and the name-only greeting. The opening prompt and the visitor's bubbles get none.
- Clicking the unselected thumb posts the rating. On success it is shown as selected (`aria-pressed` and a style). Clicking the selected thumb sends nothing.
- While a rating is being saved, both thumbs of that message are disabled, so quick clicks cannot arrive out of order.
- The reply is 204 with no body; the widget's `post` helper currently always reads JSON and has to handle this.
- Buttons have the labels "Thumbs up" and "Thumbs down".

## Files likely affected
- `apps/api/app/chat/router.py`, `service.py`, `schemas.py`
- `apps/api/README.md` (the chat routes)
- `apps/api/tests/chat/test_chat.py`
- `apps/web/src/api/schema.d.ts` (regenerated from the API)
- `apps/web/src/widget/widget.ts`, `styles.ts`
- `apps/web/tests/widget/widget.test.tsx` (bubble text assertions must still pass with buttons added)

## Tests
- API: saves `up` and `down`; a second value replaces the first; an unrated message stays null; 422 for another value or null; 404 and no change for a visitor message, a message of another session, another deployment's embed key, and an unknown message.
- Web: thumbs on replies including the fallback, none on the opening prompt or visitor bubbles; click selects; switching works; clicking the selected thumb sends no request; a failed save leaves the earlier selection.

## Risks
- The route is public and not rate limited (REQ-031). The checks above limit a caller to messages of a session whose id and embed key they already hold.

## Assumptions
- If saving fails, the earlier selection stays and the widget shows "Your rating was not saved. Please try again." in its notice line. REQ-030 does not say what happens here.
- A 404 from the rating call shows the same notice and leaves the chat usable.
