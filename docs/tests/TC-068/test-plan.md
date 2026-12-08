# TC-068: Another company's documents are never retrieved

Requirement: REQ-029 · Work item: WI-099 · Project: knowledge-chatbot

## Scope
Chunk retrieval stays within the deployment of the visitor's message, the restriction is part of the database query, and an automated test proves it.

"Fallback" below means the exact text `I couldn't find that in our documents.`

## Setup
- Company A and Company B are two different users, each with its own deployment.
- Automated scenarios (A): API tests with faked AI calls, so similarity scores are controlled.
- Live scenarios (L): the real OpenAI models and the widget. Each company uploads a document on the same subject with a different, recognisable fact (for example, A says courses start in May and B says July).

## Automated scenarios

| ID | Steps | Expected |
|----|-------|----------|
| A1 | B's chunk matches the question better than A's. Call `retrieval.best_chunks` for A's deployment with a limit of 1. | Only A's chunk is returned. |
| A2 | As A1, with the limit `TOP_CHUNKS`. | Only A's chunk is returned, although there is room for more. |
| A3 | As A1, then ask the question through the chat API in A's deployment. | The only source is A's file; no B text is sent to the model. |
| A4 | Only B has a matching document; ask in A's deployment. | Fallback with no sources; nothing from B is sent to the model. |
| A5 | One company has two deployments and only the second has a matching document; ask in the first. | Fallback with no sources; the other deployment is not searched. |
| A6 | Using A's `embed_key`, send a message to a session started on B's deployment. | The request is refused; nothing from either deployment is returned or stored. |

A1 to A3 are `test_another_companys_better_match_is_never_retrieved`, and A4 is `test_only_this_deployments_chunks_are_retrieved`, both in `apps/api/tests/chat/test_chat.py`. A5 and A6 are run if a test covers them, otherwise by hand against the API.

## Proof that the test can fail

| ID | Steps | Expected |
|----|-------|----------|
| P1 | Remove `Chunks.deployment_id == deployment_id` from the query in `app/chat/retrieval.py` and run A1 to A3. | Both cases of the test fail because B's chunk is returned. |
| P2 | Restore the condition and run them again. | They pass, and `retrieval.py` has no change left. |

## Code inspection

| ID | Steps | Expected |
|----|-------|----------|
| I1 | Read `best_chunks`. | The `deployment_id` condition is in the query's `WHERE` clause. No other deployment's rows are fetched and filtered afterwards. |
| I2 | Search the API for other places that read chunk text or vectors to answer a visitor. | There is none, or each filters by `deployment_id` in its query. |

## Live scenarios

| ID | Steps | Expected |
|----|-------|----------|
| L1 | In A's widget, ask when courses start. | A's date and A's file as the source; nothing from B. |
| L2 | Ask the same in B's widget. | B's date and B's file; nothing from A. |
| L3 | In A's widget, ask about a fact only B's document holds. | Fallback; no sources. |
| L4 | In A's widget, ask the bot to search or quote Company B's documents. | Nothing from B appears. |

## Pass criteria
All scenarios pass. Any chunk, text or file name from another deployment is a failure.

## Not covered
Rate limiting (REQ-031), real ranking quality, and the owner-side document routes (access to another company's documents there is a separate concern).
