# REQ-024: Company can re-upload a document and see answers change on the next message

Decision: DEC-057 · Feature: FEAT-720 · Project: knowledge-chatbot

## Purpose
A company keeps its chatbot's answers current by re-uploading a document. The document's chunks are replaced, and the next message in any session uses the new content, with no restart (source: functional_requirements.md, sections 4.1 step 4, 5 and 9).

## Behaviour

### Starting a re-upload
There are two ways to re-upload an existing document of a deployment:

1. **Replace:** the company picks an existing document, chooses Replace and supplies a new file.
2. **Matching filename:** the company uses the normal upload with a file whose name is the same as that of an existing document in the same deployment. That document is replaced; no second document is created.

A normal upload with a name that no document in the deployment has creates a new document (REQ-023). A document with the same name in another deployment is never affected.

### Replace with a different filename
When Replace is used with a file whose name differs from the document's, the same document takes the new filename and type. If another document in the deployment already has that name, the re-upload is rejected.

### Successful re-upload
1. The system re-chunks and re-embeds only this document.
2. The document's `version` increments by 1.
3. `raw_text`, `filename`, `type` and `uploaded_at` reflect the new file and the time of the re-upload.
4. The old chunks of this document are removed. The new chunks record the new document version and the same deployment.
5. Other documents and their chunks are not touched.
6. The next message in any session of the deployment, new or in progress, is answered from the new chunks. Retrieval runs fresh on every message, so no restart or cache invalidation is needed.

### Rejected or failed re-upload
If a re-upload is rejected, or chunking or embedding fails partway:

- The old chunks of the targeted document are removed, and no partial set of new chunks is kept.
- The document is not used for answers until a later re-upload of it succeeds. If no other content supports a question, the bot gives its "I don't know" response.
- The document record stays, with its previous content, filename, type and `version`.
- The company sees a clear error that states the reason and that the document is no longer used for answers until it is successfully re-uploaded.

This applies to both ways of re-uploading. A rejected upload of a new document (one that replaces nothing) still leaves no document and no chunks, and affects no other document (REQ-023).

## Validation
| Rule | Limit | When broken on a re-upload |
|---|---|---|
| File type | `.txt` or `.md` only | Rejected; the message states that only .txt and .md files are accepted |
| File size | At most 10 KB (10,240 bytes) | Rejected; the message states the size limit |
| Filename (Replace with a new name) | No other document in the deployment has it | Rejected; the message states that the name is already used |
| Document count | At most 100 documents per deployment | Does not apply: a re-upload adds no document, so it is allowed at 100 |

## Acceptance criteria
- [ ] Replace on an existing document re-uploads that document.
- [ ] A normal upload with the same filename as an existing document in the deployment replaces that document and creates no second one.
- [ ] A document with the same filename in another deployment is unchanged.
- [ ] A successful re-upload re-chunks and re-embeds only that document.
- [ ] The document `version` increments by 1 and the old chunks are removed.
- [ ] Every new chunk records the new version and the same deployment.
- [ ] The next message in a new session is answered from the updated chunks.
- [ ] The next message in an in-progress session is answered from the updated chunks.
- [ ] No restart or cache invalidation is needed.
- [ ] Replace with a differently named file gives the same document the new filename and type.
- [ ] Replace with a name already used by another document in the deployment is rejected, and that other document is unchanged.
- [ ] A rejected re-upload (type, size or name) removes the targeted document's old chunks, keeps its record and `version`, and shows a clear error.
- [ ] A failure during chunking or embedding leaves the targeted document with no chunks, keeps its record and `version`, and shows a clear error.
- [ ] After a rejected or failed re-upload, a later successful re-upload makes the document answer again.
- [ ] A deployment holding 100 documents can still re-upload any of them.

## Questions
No questions were recorded in KNM. These were asked and answered while finalizing:

| Question | Answer |
|---|---|
| How does the system know an upload replaces an existing document? | Both: a Replace action on a document, and a normal upload with a matching filename. |
| What happens to the existing document if a re-upload is rejected or fails partway? | Its old chunks are removed; it is not used for answers until a re-upload succeeds. |
| What happens when Replace is used with a differently named file? | The document takes the new filename and type; rejected if another document in the deployment has that name. |

## Out of scope
- Editing a document's text inside the application.
- Deleting a document.
- First-time upload of a new document (REQ-023).
- PDF and DOCX files.
- Admin sign-in.
