# WI-099: Prove tenant isolation of chunk retrieval by test

Applications: api (primary)

Requirement: REQ-029 · Decision: DEC-062 · Feature: FEAT-725

## Current state
The isolation is already in the code: `best_chunks` in `app/chat/retrieval.py` filters on `Chunks.deployment_id` in the SQL query, so other deployments' rows are never fetched. Ranking by similarity happens afterwards in Python, over that filtered set only.

`test_only_this_deployments_chunks_are_retrieved` in `tests/chat/test_chat.py` covers it through the bot's reply and the prompt. The requirement asks for a test on what retrieval returns.

## Approach
1. **Add a retrieval isolation test.** Create Company A and Company B (two users), each with its own deployment and documents, using the upload route. Make a Company B chunk match the question better than any Company A chunk.
2. **Check what retrieval returns.** Call `retrieval.best_chunks` for Company A's deployment with the question's vector and assert that every match comes from Company A's documents, and that Company B's text is absent. Use a limit that the unfiltered search would fill with Company B's chunk.
3. **Check the visitor path too.** Ask the question through the chat API in Company A's deployment and assert that no Company B text reaches the model and no Company B file is named as a source.
4. **Prove the test can fail.** Remove the `deployment_id` condition locally, run the test, confirm it fails, and restore the condition.

No change to production code, the API contract or the database schema is expected.

## Files likely affected
- `apps/api/tests/chat/test_chat.py`: the new test.
- `apps/api/app/chat/retrieval.py`: unchanged; edited only for the temporary check in step 4.

## Risks
- **A weak test can pass without the filter.** If Company B's chunk does not outrank Company A's, it may fall outside the results anyway. Step 4 guards against this.
- **The filter is checked on one query.** A retrieval query added later would need its own filter and test.
- **Fake embeddings.** The test uses predictable vectors, which is enough to prove filtering but says nothing about real ranking.

## Assumptions
- The boundary is the deployment, as the requirement states.
- "In the database query itself" is met by the SQL `WHERE` clause; ranking in Python over the filtered rows is allowed.
- The uncommitted WI-097 and WI-098 changes in the same test file stay as they are.
