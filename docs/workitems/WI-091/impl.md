# WI-091: Upload .txt/.md documents to a deployment's knowledge base

Applications: api (primary), web

Requirements: REQ-023, and the re-upload behaviour of REQ-024 · Decisions: DEC-056, DEC-057 · Features: FEAT-719, FEAT-720

## Decisions from Q&A
1. **Embeddings:** `text-embedding-3-small` through the OpenAI API directly.
2. **Choosing a deployment:** a simple list of the company's deployments; upload from there.
3. **Existing filename:** the REQ-024 re-upload behaviour is part of this work item (both Replace and matching filename).

## Approach

### API: endpoints (all signed-in)
| Endpoint | Purpose |
|---|---|
| `GET /deployments` | The company's deployments (id, persona name, created time) |
| `GET /deployments/{id}/documents` | Documents with filename, type, version, uploaded time and whether they have chunks |
| `POST /deployments/{id}/documents` | Upload one file: 201 new document, 200 when the name matches one (re-upload) |
| `PUT /deployments/{id}/documents/{document_id}` | Replace one document |

- A deployment or document that does not exist, is soft-deleted or belongs to another company gives 404.
- Files are sent as multipart, one per request (adds `python-multipart`). The server reads at most 10,241 bytes of a file.
- Both GET responses send `Cache-Control: no-store`; otherwise the memory cache would show a stale list for up to 30 seconds after an upload.

### API: validation
- Name already in the deployment (exact match): re-upload. Otherwise a new document.
- Type from the extension, `.txt` or `.md`, case-insensitive.
- Size at most 10,240 bytes.
- The text must be valid UTF-8 (a BOM is removed) and not blank.
- New documents only: fewer than 100 documents in the deployment.
- Replace with a different name: no other document in the deployment has it.
- Each rejection has its own error code and a message that states the reason.

### API: chunking and embedding
- Split on paragraph boundaries into chunks of about 1,000 characters with 150 overlap; hard-split a longer paragraph. A 10 KB file is about a dozen chunks, sent in one embeddings request.
- Call the embeddings endpoint with the existing `httpx` dependency, behind a small interface that tests replace. A timeout, error response or missing `OPENAI_API_KEY` fails the upload.
- Store each vector as little-endian float32 bytes. Each chunk records the deployment, document and document version.

### API: storing
- Embed first, then write in one short transaction.
- **New document:** document (version 1) and chunks are committed together. A rejection or failure stores nothing.
- **Re-upload:** update filename, type, `raw_text`, `uploaded_at` and `version` + 1, delete the old chunks and insert the new ones, in one transaction.
- **Rejected or failed re-upload:** delete the document's chunks, leave its record and version unchanged, and answer with the reason plus "not used for answers until it is successfully re-uploaded". The deletion must be committed explicitly: `get_session` rolls back when a handler raises.
- The 100-document limit and the duplicate-name check are part of the insert statement itself, so concurrent uploads cannot pass them. A re-upload that finds the version already changed by another request gives 409 and changes nothing.

### Web
- "My deployments" page listing the company's deployments, with a link to create one; it becomes the page after sign-in.
- Documents page for a deployment: the limits, a multi-file picker and Upload, and a table of file, version and status ("Indexed" or "Not used in answers") with Replace on each row.
- Files are uploaded one at a time, each with its own result or error.
- Before a re-upload (Replace, or a matching name), show the warning from the REQ-024 mock and let the company cancel.
- Link to the documents page from the "Deployment created" screen.
- Leave validation to the API, so that a rejected re-upload has the effect REQ-024 defines.
- Regenerate the typed client.

## Files likely affected
- `apps/api/app/documents/` (new): router, schemas, service, chunking, embeddings
- `apps/api/app/deployments/`: list endpoint
- `apps/api/app/glue/routes.py`, `config.py`
- `apps/api/requirements.in`, `requirements.txt`, `.env.example`, `README.md`
- `apps/api/tests/documents/` (new), `tests/deployments/`
- `apps/web/src/documents/` (new), `src/deployments/`, `src/app/router.tsx`, `src/auth/SignInPage.tsx`
- `apps/web/src/api/schema.d.ts`, `apps/web/tests/`

No database schema change: `documents` and `chunks` already exist.

## Configuration
- `OPENAI_API_KEY` (API only; never sent to the web app or logged).

## Tests
- Validation: 10,240 bytes accepted, 10,241 rejected; wrong type; blank and non-UTF-8; 100th accepted, 101st rejected; re-upload allowed at 100.
- New upload: version 1, chunks carry the right deployment; rejection or embedding failure leaves nothing.
- Re-upload: both routes; version + 1; only that document's chunks change; the same name in another deployment is untouched; name clash on Replace.
- Rejected or failed re-upload removes the chunks and keeps the record; a later success restores them.
- Isolation: another company gets 404 on every endpoint.
- Web: deployment list, upload results, re-upload warning.
- Tests use a fake embedder and never call OpenAI.

## Risks
- Document text is sent to OpenAI.
- As REQ-024 requires, one bad re-upload (including a temporary OpenAI outage) removes a working document from answers until a re-upload succeeds.
- REQ-024 is `finalized`, not `approved`; a change at approval would mean rework here.
- The DB design's CHECK constraints and composite foreign key are not in the migration, so these rules are enforced by the application only.

## Assumptions
- Filename matching is exact and case-sensitive.
- Blank and non-UTF-8 files are rejected; the requirements do not mention them.
- The chunk size and overlap are starting values, to be tuned when retrieval is built.

## Out of scope
- Retrieval and chat, so REQ-024's "next message is answered from the new chunks" criteria are verified with that work. This item only ensures old chunks are gone and new ones are stored.
- Deleting or editing documents, editing deployments, PDF and DOCX.
