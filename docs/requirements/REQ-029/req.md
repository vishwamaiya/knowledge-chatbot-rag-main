# REQ-029: Company can rely on its documents never being retrieved for another company's visitors

Decision: DEC-062 · Feature: FEAT-725 · Project: knowledge-chatbot

## Purpose
A company can be sure its documents are never retrieved for another deployment's visitors. Multi-tenancy isolation is the most important requirement, and it has to be proven by a test (source: DEC-062, citing section 6 of 01-detailed-functional-requirements.md).

## Behaviour

### Retrieval
- Chunk retrieval for a visitor's message searches only the chunks of the deployment that the message belongs to.
- The restriction on `deployment_id` is part of the database query itself. Chunks of other deployments are not fetched and then discarded in application code.
- The boundary is the deployment: another company's deployment is never searched.
- It holds even when another deployment's chunk matches the question better than any chunk of the visitor's own deployment.
- When the visitor's own deployment has nothing that supports an answer, the bot says it could not find one (REQ-028). It does not look in other deployments.

### Proof by test
- An automated test sets up Company A and Company B, each with its own deployment and documents, and shows that a question asked in Company A's deployment never returns Company B's chunks.
- The test data includes a Company B chunk that would rank among the results if the search were not filtered, so that removing the `deployment_id` filter from the query makes the test fail.
- The test checks what retrieval returns, not only the wording of the bot's reply.

## Acceptance criteria
- [ ] Chunk retrieval is filtered by `deployment_id` in the database query itself, not afterwards in application code.
- [ ] An automated test proves that Company A's question can never return Company B's chunks.
- [ ] That test fails if the `deployment_id` filter is removed from the query.

## Questions
No questions were recorded in KNM.

## Out of scope
- Rate limiting (REQ-031).
- Any new screen or API field.
