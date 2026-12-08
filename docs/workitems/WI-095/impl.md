# WI-095: Embeddable chat widget with combined opening prompt

Applications: web (primary), api

Requirement: REQ-025 · Decision: DEC-058 · Feature: FEAT-721 · Builds on: WI-094

## Starting point
WI-094 already provides `POST /chat/sessions` and `POST /chat/sessions/{session_id}/messages`, and returns 404 for an unknown or deleted deployment or company. `chat_sessions.visitor_name` exists. There is no widget.

## Approach

### Widget (web)
- A single self-contained script, `widget.js`, built separately from the admin app into `apps/web/dist` and served by Firebase Hosting.
- Embedded as `<script src="https://<host>/widget.js" data-embed-key="..."></script>`. The API base is `<script origin>/api`, so the embed key is the only deployment-specific value.
- Plain TypeScript with no React or Chakra, to keep the script small. It renders in a shadow root so page and widget styles do not affect each other.
- Floating button, panel with header and close control, message list, message box and Send.
- Every open starts a new session and an empty conversation. Closing discards it. Nothing is written to cookies or browser storage. A reply that arrives after its panel was closed is ignored.
- Message text is inserted as text, never as HTML.
- 404 from session start or from a message: header "Chat", "Chat is unavailable.", input disabled.
- Input is disabled while the session starts and while a reply is pending. A network error or 502 shows a retry message and keeps the typed text.
- Source filenames are not displayed (REQ-026).

### API
- `POST /chat/sessions` also returns `persona_name` and `opening_message`: "I am {persona_name}, please tell me your name, also please state your query." The opening message is not stored as a `Messages` row.
- First message of a session only (no earlier messages): one model call returns the name, if clearly given, and the question, if any.

| Extracted | Behaviour |
|---|---|
| Name and question | Save `visitor_name`; answer the question |
| Question only | Answer; `visitor_name` stays empty |
| Name only | Save `visitor_name`; reply with a fixed greeting by name that asks for the question; no retrieval, no sources |
| Neither | Treat the whole message as a question |

- The stored user message is the original text. The extraction tokens are added to `cost`.
- A failed or unreadable extraction gives 502 and stores nothing, as the answer path does now. The name is saved in the same transaction as the messages.
- The extracted name is trimmed and length-limited.
- CORS: `/chat/*` must accept any origin without credentials, because the widget runs on company sites. Other routes keep the `CORS_ORIGINS` setting.

## Files likely affected
- `apps/web/src/widget/` (new): entry, panel, API calls
- `apps/web/vite.widget.config.ts` (new), `apps/web/package.json` (build both outputs)
- `apps/web/src/api/schema.d.ts`: regenerated
- `apps/web/tests/widget/` (new)
- `apps/api/app/chat/`: schemas, service, config, new name-extraction module
- `apps/api/app/http/app.py` or the middleware glue: CORS for `/chat/*`
- `apps/api/tests/chat/`, `apps/api/README.md`
- `functions/main.py`: see the first risk

No database schema change.

## Tests
Tests replace the model and embedder and never call OpenAI.
- API: the four first-reply cases; later messages run no extraction; extraction failure stores nothing; session response holds the persona name and opening message, never the persona system prompt; unknown and deleted keys create no session; cross-origin preflight succeeds on `/chat/*` only.
- Widget (jsdom): button appears; open starts a session; reopen starts a new empty one; unavailable state; HTML in a message is not rendered.
- Manual: a plain HTML page served from a different origin, using the built script.

## Risks
- **Production answers may not work yet:** `SECRETS` in `functions/main.py` lists only the database values, not `OPENAI_API_KEY`. Check how the key reaches the function before deploying.
- **No rate limit** (REQ-031). The widget makes the paid endpoints publicly reachable, and the first message now costs an extra model call.
- Any site that copies an embed key can use that deployment; the requirement defines no domain allow list.
- The first message, including any name, is sent to OpenAI.
- A company page with a strict Content Security Policy may block the script, its styles or its API calls.

## Assumptions
- The widget and API are served from the same Firebase Hosting origin.
- Extraction uses the existing completion model.
- `ended_at` is not set on close.

## Out of scope
- Answer content and citations (REQ-026), follow-ups (REQ-027), "I don't know" (REQ-028), feedback (REQ-030), rate limiting (REQ-031).
- Visitor sign-in or memory, and an admin screen that shows the script tag.
