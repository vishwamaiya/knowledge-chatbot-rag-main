# api

Python API (FastAPI). The virtual environment is not created for you.

```
python3 -m venv .venv && source .venv/bin/activate
pip install pip-tools
pip-compile requirements.in -o requirements.txt   # after requirements.in changes
pip install -r requirements.txt
```

Run, test and lint commands are added by the modules (python-build, pytest-testing, python-quality).

## Sign-in (Firebase Authentication)

Signed-in requests send a Firebase ID token as `Authorization: Bearer <token>`. Set `FIREBASE_PROJECT_ID` to the
project whose tokens are accepted (in Cloud Functions it is taken from the function's own project). Without it every
request with a token fails with 500. In the Firebase console enable the email/password sign-in method and add the admin
users. Every user of the project becomes a company on first use, so leave self sign-up disabled.

Checking tokens needs network access to Google's public keys.

## Deployments

`POST /deployments` (signed in), body `persona_name` and `persona_system_prompt`. Returns 201 with `id`, the persona,
a generated `embed_key`, `max_history_turns`, `rate_limit_per_minute` and `created_at`. Errors: 401 not signed in,
403 the company was deleted, 422 invalid input.

`GET /deployments` (signed in) lists the company's deployments.

## Documents

`GET /deployments/{id}/documents` lists them. `POST` on the same path uploads one file (multipart field `file`):
201 for a new document, 200 when the name matches an existing one, which is then replaced.
`PUT /deployments/{id}/documents/{document_id}` replaces one document. Files are `.txt` or `.md`, UTF-8, at most
10,240 bytes, at most 100 per deployment. A rejected or failed re-upload removes that document's chunks until a later
re-upload succeeds. Errors carry `error` and `message`.

Uploading needs `OPENAI_API_KEY`: the document text is sent to OpenAI for embedding.

## Chat

Public, no sign-in, callable from any origin. `POST /chat/sessions` with `embed_key` returns a `session_id`, the
`persona_name` and the `opening_message`. The first message of a session is also sent to OpenAI to read the visitor's
name (`visitor_name`) and question; a name alone is answered with a greeting.

Companies embed the widget with `<script src="https://<host>/widget.js" data-embed-key="..."></script>`.

`POST /chat/sessions/{session_id}/messages` with `embed_key` and `text` (at most 2,000 characters) returns `answer` and
`sources` (file names of the documents the model says it used; none when it does not know). Each message reads the deployment's current chunks, so a re-uploaded document is used at once.
The question, the matching chunks and the session's last `max_history_turns` question and reply pairs (default 10) are
sent to OpenAI (`gpt-4o`). After the first message, an extra call first rewrites a follow-up into a standalone question
to search for. `cost` covers every call. All messages stay stored; a new session starts with no history.
Errors: 404 unknown key or session, 422 invalid input, 429 too many messages, 502 OpenAI failed.

A session may send at most the deployment's `rate_limit_per_minute` messages (default 10) in any 60 seconds. A message
over the limit gets 429 and is not stored or sent to OpenAI, and it does not count. A message that was let through
counts even if answering it failed.

`POST /chat/sessions/{session_id}/messages/{message_id}/feedback` with `embed_key` and `feedback` (`up` or `down`) saves
the visitor's rating of a reply (204); a later one replaces it. Errors: 404 unknown key or session, or not a reply of
this session, 422 invalid input.

`MIN_RELEVANCE_SCORE` is 0.30 (`app/chat/config.py`): below it the bot says it does not know. It is a starting value,
not yet tuned against real questions. To tune it, run
`python -m scripts.tune_relevance` (needs `OPENAI_API_KEY`): it scores sample questions against `scripts/sample_kb`.
An answer that relies on no document extract is also replaced by the does-not-know reply.

**Each message costs money. The limit is per session only: nothing limits how often new sessions are started.**

The tables come from the files in `migrations/`, applied in order; for a local database `python -m scripts.db_push` creates missing ones.
