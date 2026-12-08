# TC-060: Upload .txt/.md documents to a deployment's knowledge base

Requirement: REQ-023 · Work item: WI-091 · Project: knowledge-chatbot

## Scope
Uploading new documents to a deployment, as described in REQ-023, its mock and the WI-091 plan.

Out of scope: re-upload and Replace behaviour (REQ-024; S8 only checks that a matching name creates no second document), retrieval and chat, deleting documents, PDF and DOCX support.

## Preconditions
- The application is running against a test database, with a valid `OPENAI_API_KEY` in the API configuration.
- Company A is signed in and has two deployments, D1 and D2, with no documents.
- A second company, Company B, exists.
- The tester can inspect the stored `Document` and `Chunk` records.

## Test data
| File | Content |
|---|---|
| `faq.md` | Valid UTF-8 text, about 4 KB, several paragraphs |
| `courses.txt` | Valid UTF-8 text, about 7 KB |
| `exact.txt` | Valid UTF-8 text, exactly 10,240 bytes |
| `over.txt` | Valid UTF-8 text, exactly 10,241 bytes |
| `handbook.md` | Valid UTF-8 text, about 14 KB |
| `brochure.pdf`, `brochure.docx`, `noextension` | Any small file |
| `UPPER.MD` | Small valid UTF-8 text |
| `blank.txt` | Only spaces and line breaks |
| `latin1.txt` | Text containing bytes that are not valid UTF-8 |
| `bom.txt` | Valid UTF-8 text starting with a byte order mark |

## Scenarios

### S1. Upload a .md and a .txt file
1. Open "My deployments", select D1 and open its documents page.
2. Check the limits shown on the page.
3. Choose `faq.md` and `courses.txt` and select **Upload**.

Expected:
- The page states: `.txt` and `.md` only, up to 10 KB each, up to 100 documents.
- Each file has its own result and is listed at version 1 with status "Indexed".

### S2. Stored document and chunks
1. After S1, inspect the records for D1.

Expected:
- One `Document` per file, with `filename`, `type` (`md` for `faq.md`, `txt` for `courses.txt`), `raw_text` equal to the file's full text, `uploaded_at` set to the upload time and `version` = 1.
- Each document has at least one chunk. Every chunk has an embedding and records D1, its document and version 1.
- D2 has no documents and no chunks.

### S3. Size limit boundary
1. Upload `exact.txt` to D1.
2. Upload `over.txt`, then `handbook.md`.

Expected:
- `exact.txt` is accepted and indexed.
- `over.txt` and `handbook.md` are rejected with a message that states the 10 KB limit.
- No document or chunks are stored for the rejected files.

### S4. Unsupported file types
1. Upload `brochure.pdf`, `brochure.docx` and `noextension` to D1.

Expected:
- Each is rejected with a message that only `.txt` and `.md` files are accepted.
- No document or chunks are stored for them.

### S5. Extension case
1. Upload `UPPER.MD` to D1.

Expected: it is accepted and stored with `type` = `md`.

### S6. Blank and non-UTF-8 content (WI-091 assumption)
1. Upload `blank.txt`, then `latin1.txt`.
2. Upload `bom.txt`.

Expected:
- `blank.txt` and `latin1.txt` are each rejected with a message that states the reason, and nothing is stored.
- `bom.txt` is accepted, and its `raw_text` does not start with the byte order mark.

### S7. Mixed batch
1. Choose `new.md` (small, valid), `brochure.pdf` and `handbook.md` together and select **Upload**.

Expected: `new.md` is indexed. The other two each show their own rejection reason and do not stop the valid file.

### S8. Matching filename creates no second document
1. With `faq.md` already in D1, upload `faq.md` again and confirm the re-upload warning.

Expected: D1 still has exactly one document named `faq.md`.

### S9. Same filename in another deployment
1. Upload `faq.md` to D2.

Expected:
- D2 gets a new document at version 1, with chunks recorded against D2 only.
- D1's `faq.md` and its chunks are unchanged.

### S10. 100-document limit
1. Seed D1 so that it holds 99 documents.
2. Upload a new valid file.
3. Upload another new valid file.
4. Upload `faq.md` (name already in D1) and confirm.
5. Upload a new valid file to D2.

Expected:
- Step 2 is accepted (100th document).
- Step 3 is rejected with a message that states the 100-document limit. D1 still has 100 documents and no chunks exist for the rejected file.
- Step 4 is allowed and D1 still has 100 documents.
- Step 5 is accepted; the limit applies per deployment.

### S11. Embedding failure leaves nothing behind
1. Start the API with a missing or invalid `OPENAI_API_KEY`.
2. Upload a new valid file to D2.

Expected: the upload fails with an error message, and no document or chunks are stored for the file. Restore the key afterwards.

### S12. Another company cannot upload
1. As Company B, send an upload request to `POST /deployments/{D1}/documents`.
2. As Company B, request `GET /deployments/{D1}/documents`.

Expected: both return 404. D1's documents and chunks are unchanged.

## Pass criteria
All of S1 to S12 meet their expected results.

## Traceability
| Acceptance criterion (REQ-023) | Scenarios |
|---|---|
| `.txt`/`.md` accepted, chunked and embedded for this deployment only | S1, S2, S5 |
| Up to 10,240 bytes is within the limit | S3 |
| Larger than 10 KB is rejected with a clear message | S3 |
| Other file types are rejected with a clear message | S4 |
| The 101st document is rejected with a clear message | S10 |
| A rejected new file leaves no document or chunks | S3, S4, S6, S10 |
| A matching name creates no second document | S8, S10 |
| `type`, `raw_text`, `uploaded_at` and `version` are recorded | S2 |
| A new document has `version` = 1 | S1, S2, S9 |
| No chunk is stored against another deployment | S2, S9 |
