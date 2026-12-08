# TC-061: Re-upload a document and replace its chunks

Requirement: REQ-024 · Work item: none (the re-upload behaviour was built in WI-091) · Project: knowledge-chatbot

## Scope
Re-uploading an existing document, by **Replace** or by uploading a file with a matching name, as described in REQ-024, its mock and the WI-091 plan.

Out of scope: first-time upload (REQ-023, TC-060), deleting or editing documents, PDF and DOCX files.

S11 and S12 need chat, which is not built yet. They are deferred (see "Deferred scenarios").

## Preconditions
- The application is running against a test database, with a valid `OPENAI_API_KEY` in the API configuration.
- Company A is signed in and has two deployments, D1 and D2.
- D1 holds `faq.md` and `courses.txt` at version 1, both "Indexed". D2 holds its own `faq.md` at version 1.
- A second company, Company B, exists.
- The tester can inspect the stored `Document` and `Chunk` records. Before each scenario, note the records it expects to stay unchanged.

## Test data
| File | Content |
|---|---|
| `faq.md` (v1) | Valid text including "Courses start in May." |
| `faq.md` (v2) | Valid text including "Courses start in June.", clearly different from v1 |
| `courses.txt` | Valid text |
| `faq-2027.txt` | Small valid text |
| `over.md` | Valid UTF-8 text, 10,241 bytes |
| `brochure.pdf` | Any small file |
| `blank.txt` | Only spaces and line breaks |

## Scenarios

### S1. Replace a document
1. On D1's documents page, select **Replace** on `faq.md`.
2. Check the text shown, choose `faq.md` (v2) and select **Re-upload**.

Expected:
- Before the re-upload, the page warns that if it fails, `faq.md` stops being used for answers until a re-upload succeeds.
- `faq.md` shows version 2 and "Indexed". The list has no new row.
- The document keeps its id. `raw_text`, `type` and `uploaded_at` reflect the new file and the time of the re-upload.
- No version 1 chunks remain for it. Every new chunk has an embedding and records D1, this document and version 2, with the new text.
- `courses.txt`, its chunks, and everything in D2 are unchanged.

### S2. Upload a file with a matching name
1. Choose `faq.md` with the normal file picker and select **Upload**.
2. Select **Cancel** at the warning.
3. Choose it again, select **Upload**, then **Continue**.

Expected:
- Step 2 changes nothing.
- Step 3 raises the same document's version by 1. D1 still has exactly one `faq.md`, and its old chunks are replaced.
- D2's `faq.md` and its chunks are unchanged.

### S3. Replace with a differently named file
1. Replace `faq.md` with `faq-2027.txt`.

Expected: the same document (same id) is now named `faq-2027.txt`, with `type` = `txt` and its version raised by 1. Its chunks are the new ones. No second document exists.

### S4. Replace with a name another document has
1. Replace `faq.md` with a file named `courses.txt`.

Expected:
- The re-upload is rejected. The message states that the name is already used and that `faq.md` is not used for answers until it is successfully re-uploaded.
- `faq.md` keeps its record, name, content, type and version, has no chunks and shows "Not used in answers".
- The existing `courses.txt` and its chunks are unchanged.

### S5. Rejected re-upload: size, type and content
Start each case with `faq.md` "Indexed".
1. Replace it with `over.md`.
2. Replace it with `brochure.pdf`.
3. Replace it with `blank.txt` (WI-091 assumption).
4. Upload an oversized file named `faq.md` with the normal picker and continue past the warning.

Expected, in every case:
- A message states the reason (10 KB limit; only `.txt` and `.md`; no readable text) and that `faq.md` is not used for answers until it is successfully re-uploaded.
- `faq.md` keeps its record, previous content, filename, type and version, has no chunks and shows "Not used in answers".
- Other documents and their chunks are unchanged.

### S6. Failure during embedding
1. Restart the API with an invalid `OPENAI_API_KEY`.
2. Replace `faq.md` with `faq.md` (v2).

Expected: an error states that the file could not be indexed and that `faq.md` is not used for answers. The record and version are unchanged and the document has no chunks, partial or old. Restore the key afterwards.

### S7. Recovery
1. After S5 or S6, replace `faq.md` with a valid file.

Expected: the version rises by 1 from the last successful version, new chunks are stored and the status returns to "Indexed".

### S8. Re-upload at the 100-document limit
1. Seed D1 so that it holds 100 documents.
2. Replace one of them.
3. Upload a file whose name matches another of them and continue.

Expected: both succeed and D1 still has 100 documents.

### S9. Another company cannot replace
1. As Company B, send `PUT /deployments/{D1}/documents/{faq id}` with a valid file.
2. As Company B, send `POST /deployments/{D1}/documents` with a file named `faq.md`.

Expected: both return 404. D1's documents and chunks are unchanged.

### S10. Replace a document through the wrong deployment
1. As Company A, send `PUT /deployments/{D2}/documents/{D1 faq id}`.

Expected: 404. Both deployments are unchanged.

## Deferred scenarios (need chat)

### S11. In-progress session
1. In a chat session on D1, ask "When do courses start?" and note the answer.
2. Re-upload `faq.md` (v2) without restarting anything.
3. Ask again in the same session.

Expected: the second answer says June, comes from the new chunks and cites `faq.md`.

### S12. New session, and a failed re-upload
1. Open a new session on D1 and ask the same question.
2. Cause a rejected re-upload of `faq.md`, then ask again, with no other document covering the question.

Expected: step 1 answers June. Step 2 gives the "I don't know" response.

## Pass criteria
S1 to S10 meet their expected results. S11 and S12 are not run: until they pass, in this test case or in one for the chat requirement, the REQ-024 criteria about the next message are **unverified**.

## Traceability
| Acceptance criterion (REQ-024) | Scenarios |
|---|---|
| Replace re-uploads that document | S1 |
| A matching name replaces it and creates no second document | S2 |
| The same name in another deployment is unchanged | S1, S2 |
| Only that document is re-chunked and re-embedded | S1 |
| Version rises by 1 and old chunks are removed | S1, S2 |
| New chunks record the new version and the same deployment | S1 |
| Next message in a new session uses the new chunks | S12 (deferred) |
| Next message in an in-progress session uses the new chunks | S11 (deferred) |
| No restart or cache invalidation is needed | S11 (deferred) |
| Replace with a different name renames the document | S3 |
| Replace with a used name is rejected | S4 |
| A rejected re-upload removes chunks, keeps the record, shows an error | S4, S5 |
| A failure leaves no chunks, keeps the record, shows an error | S6 |
| A later successful re-upload makes the document answer again | S7 (chunks); S12 for answers |
| A deployment with 100 documents can re-upload any of them | S8 |
