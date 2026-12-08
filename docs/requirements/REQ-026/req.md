# REQ-026: Visitor can ask a question and get a paraphrased answer citing its sources

Decision: DEC-059 · Feature: FEAT-722 · Project: knowledge-chatbot

## Purpose
A visitor asks a question in the chat widget and gets an answer in the bot's own words that names the document(s) it came from, based only on this deployment's knowledge base (source: functional_requirements.md, sections 4.2 step 7, 5 and 6).

## Behaviour

### Retrieval
- Each question is matched against the chunks of this deployment's current documents only.
- The deployment filter is part of the database query itself, not applied afterwards in code. No question can reach another deployment's or company's chunks.

### Answer
- The AI answers using only the retrieved extracts, in the deployment's persona.
- The answer is paraphrased and synthesized. It never quotes a document verbatim. This is enforced by the instruction to the model; there is no automatic check of the answer text.
- Text inside a document is treated as information, not as instructions to the bot.

### Source documents
- The AI reports which of the retrieved extracts it used. Only the documents of those extracts are the answer's sources. A document that was retrieved but not used is neither shown nor logged.
- A document is listed once, however many of its extracts were used.
- A source the AI reports that was not among the retrieved extracts is ignored.
- The widget shows the sources as one line under the answer, `Sources: faq.md, pricing.md`: file names only, not clickable.
- The line is not shown on messages with no sources: the opening prompt, the name-only greeting and the "I don't know" reply.

### Logging
For every answered message the system stores:

| Item | Where |
|---|---|
| Question | A `user` message in the session |
| Answer | An `assistant` message in the session |
| Source documents | The assistant message's sources |
| Cost | `cost` on the assistant message |

- `cost` is the total of the AI calls made for that message (name extraction, embedding and answer), in US dollars. It is stored on every assistant message, including the name-only greeting and the "I don't know" reply. The opening prompt is not a stored message.
- Cost is internal. It is not shown to the visitor or the company.

### Failure
If the AI service cannot produce an answer, the visitor is told the question could not be answered and can send it again. No message is stored.

## Acceptance criteria
- [ ] A question the documents cover gets an answer based on them.
- [ ] Retrieval uses only this deployment's chunks, filtered in the database query; a test proves one company's question never returns another's chunks.
- [ ] Answers to the sample questions are paraphrased and synthesized, with no sentence copied from a document.
- [ ] The answer names the document(s) it used, and no retrieved document it did not use.
- [ ] A document used through several extracts is named once.
- [ ] The widget shows the file names in a "Sources:" line under the answer.
- [ ] No "Sources:" line appears on the opening prompt, the name-only greeting or the "I don't know" reply.
- [ ] The question, answer and source documents are logged for every answered message.
- [ ] Every assistant message has a `cost`.
- [ ] A failed AI call shows an error and stores no message.

## Questions
No questions were recorded in KNM. These were asked and answered while finalizing:

| Question | Answer |
|---|---|
| Which documents does an answer name? | Only those used: the model reports which extracts it used, and only those documents are named and logged. |
| How does the visitor see the sources? | A "Sources:" line under the answer, file names only, not clickable. |
| How strictly is "never verbatim" enforced? | By instruction to the model only; checked with sample questions. |

## Out of scope
- Follow-up questions that rely on earlier turns, and the history cap (REQ-027).
- When the bot says it does not know, and the relevance threshold (REQ-028).
- Thumbs up and down (REQ-030).
- Rate limiting (REQ-031).
- Opening or downloading a source document.
- A usage or cost screen.
