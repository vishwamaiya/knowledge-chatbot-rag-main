# WI-094: Answer the next message from a re-uploaded document

Applications: api (primary), web

Requirement: REQ-024 · Decision: DEC-057 · Feature: FEAT-720 · Builds on: WI-091

## Decision from Q&A
Build a minimal retrieval and answer path now, enough to meet REQ-024 for new and in-progress sessions.

## Starting point
WI-091 already does the re-upload: Replace and matching filename, version increment, chunk replacement and failure handling. This item adds only what is needed to show that the next message is answered from the current chunks.

## Approach

### Endpoints (anonymous, identified by the deployment's embed key)
| Endpoint | Purpose |
|---|---|
| `POST /chat/sessions` with `embed_key` | Start a session; returns the session id |
| `POST /chat/sessions/{session_id}/messages` with `embed_key`, `text` | Answer one message; returns the answer and the source filenames |

- An unknown embed key, a soft-deleted deployment, or a session of another deployment gives 404.
- `text` must not be blank and is at most 2,000 characters.

### Each message
1. Embed the question with the existing `embed` function.
2. Read the chunks with `deployment_id` filtered in the SQL query itself, joined to their documents for the filename. Nothing is held between messages.
3. Score by cosine similarity in Python and keep the best 4. This works the same on local SQLite and Turso.
4. If there are no chunks, or the best score is below `MIN_RELEVANCE_SCORE`, answer "I couldn't find that in our documents." without calling the chat model.
5. Otherwise call OpenAI `gpt-4o` with `httpx`. The prompt holds the persona prompt, the chunks and the question, and instructs the model to answer only from the chunks, in its own words, and to say it does not know when they do not support an answer.
6. The cited sources are the documents of the chunks sent to the model. The fallback has none.
7. Store the user and assistant messages, `message_sources` and `cost` (from the token usage of the embedding and chat calls) in one transaction.

- Earlier turns are not sent to the model, so an old answer cannot carry old document content into a new one.
- An OpenAI timeout, error or missing key gives 502 and stores nothing.

### Configuration
- `MIN_RELEVANCE_SCORE`: a constant in config, starting at 0.30, tuned against sample questions and recorded in the README.
- `OPENAI_API_KEY`: already present.

## Files likely affected
- `apps/api/app/chat/` (new): router, schemas, service, retrieval, completion
- `apps/api/app/documents/embeddings.py`: expose the token usage needed for cost
- `apps/api/app/glue/routes.py`, `config.py`
- `apps/api/tests/chat/` (new), `apps/api/README.md`
- `apps/web/src/api/schema.d.ts`: regenerated typed client; no web screens change

No database schema change: `chat_sessions`, `messages` and `message_sources` already exist.

## Tests
Tests replace the embedder and the chat model and never call OpenAI.
- After a successful re-upload, the next message in an existing session and in a new session uses only the new chunks and cites the document.
- Both re-upload routes, with no restart or cache clearing between messages.
- After a rejected or failed re-upload, the document is not used; a later success restores it.
- Isolation: a deployment never retrieves another's chunks, and the test fails if the SQL filter is removed.
- Fallback below the threshold and with no chunks.
- Unknown embed key and a session of another deployment give 404.

## Risks
- **No rate limit yet** (REQ-031). The endpoints are public and each message costs money, so they should not be exposed publicly until it exists.
- Visitor questions and document chunks are sent to OpenAI.
- A prompt instruction cannot guarantee that the model never quotes a document word for word.
- REQ-025, REQ-026, REQ-028 and REQ-029 are still `created`. This path overlaps them and may need rework when they are approved.
- Scoring in Python reads every chunk of the deployment on each message; acceptable at the 100-document limit, not much beyond it.

## Assumptions
- `gpt-4o` and `text-embedding-3-small`, as in the technology stack document.
- The framework stays FastAPI as already built, although that document names Express.

## Out of scope
- The chat widget and embedding it, the opening prompt and visitor name (REQ-025).
- Follow-up questions and history (REQ-027).
- Feedback (REQ-030) and rate limiting (REQ-031).
