# REQ-023: Company can upload .txt/.md documents to its knowledge base

Decision: DEC-056 · Feature: FEAT-719 · Project: knowledge-chatbot

## Purpose
A company supplies the knowledge its chatbot answers from by uploading its own `.txt` and `.md` documents to a deployment. The documents are chunked and embedded for that deployment only (source: functional_requirements.md, sections 4.1 steps 1-2, "Upload limits (MVP)" and 6; scope item CHAT-004).

## Behaviour
1. The company uploads one or more `.txt` / `.md` files to one of its deployments.
2. Each file is validated against the type, size and document count limits below. A file whose name matches that of an existing document in the same deployment is a re-upload of that document and is handled by REQ-024; it creates no second document and does not count against the document limit. A document with the same name in another deployment has no effect.
3. For each accepted new file the system stores a `Document` against that deployment with:
   - `filename`: the uploaded file name
   - `type`: `txt` or `md`
   - `raw_text`: the full text of the file
   - `uploaded_at`: the time of the upload
   - `version`: 1 for a newly uploaded document
4. The system splits the document into chunks, creates an embedding for each chunk and stores the chunks against the same deployment only. Each chunk records its document and document version.
5. A rejected new file produces a clear error message, and no document or chunks are stored for it. What a rejected re-upload does to the existing document is defined in REQ-024.

## Validation
| Rule | Limit | When broken |
|---|---|---|
| File type | `.txt` or `.md` only | Rejected; the message states that only .txt and .md files are accepted |
| File size | At most 10 KB (10,240 bytes) per document | Rejected; the message states the size limit |
| Document count | At most 100 documents per deployment | The 101st is rejected; the message states the document limit. A re-upload (matching filename) is still allowed |

## Isolation
Documents and chunks belong to exactly one deployment. Every chunk carries that deployment's id, so that retrieval can filter by deployment in the query itself.

## Acceptance criteria
- [ ] A `.txt` or `.md` file within the limits is accepted, then chunked and embedded against this deployment only.
- [ ] A file of up to 10,240 bytes is within the size limit.
- [ ] A file larger than 10 KB is rejected with a clear error message.
- [ ] Any other file type is rejected with a clear error message.
- [ ] A deployment cannot hold more than 100 documents; the 101st is rejected with a clear message.
- [ ] A rejected new file leaves no document and no chunks behind.
- [ ] A file with the same name as an existing document in the deployment creates no second document (it is handled as a re-upload, REQ-024).
- [ ] The stored document records `type`, `raw_text`, `uploaded_at` and `version`.
- [ ] A new document has `version` = 1.
- [ ] No chunk created by an upload is stored against any other deployment.

## Questions
None were raised for this requirement; no answers shape the text.

## Out of scope
- Re-uploading or editing an existing document (FEAT-720, REQ-024).
- PDF and DOCX files.
- Retrieval and answering at chat time.
- Admin sign-in.
