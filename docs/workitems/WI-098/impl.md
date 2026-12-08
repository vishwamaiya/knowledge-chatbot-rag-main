# WI-098: Enforce and tune the I-don't-know fallback

Applications: api (primary)

Requirement: REQ-028 · Decision: DEC-061 · Feature: FEAT-724

## Current state
Most of the behaviour is already in the code: `MIN_RELEVANCE_SCORE` (0.30) and `FALLBACK_ANSWER` are in `app/chat/config.py`; `service.answer` returns the fallback when there are no chunks or the best score is below the threshold; the answer rules tell the model to use only the extracts and to reply with the fallback when they do not answer. What is missing is a guard on the model's reply, test coverage and a tested threshold.

## Approach
1. **Guard the model's reply.** In `answering.answer`, when the model names no valid extract, or its text contains the fallback sentence, return exactly `FALLBACK_ANSWER` with no sources. Today an answer that cites nothing is passed through, so it could come from general knowledge. Tokens are still counted in `cost`.
2. **Cover the acceptance criteria with tests** (list below).
3. **Tune the threshold.** Use the team's own sample `.txt`/`.md` files within the upload limits, with questions they answer and questions they do not. Compare the best-chunk scores from the real embedding model and set `MIN_RELEVANCE_SCORE`.
4. **Record it in the README.** State the value (matching config) and the knowledge base it was tested with, replacing "not yet tuned".

The widget, the API contract and the database schema do not change.

## Files likely affected
- `apps/api/app/chat/answering.py`: the guard.
- `apps/api/app/chat/config.py`: the threshold, if tuning changes it.
- `apps/api/tests/chat/test_chat.py`: tests.
- `apps/api/README.md`: value and knowledge base tested.

## Tests
- Best score below the threshold gives the fallback, with no answer call.
- A score equal to the threshold is answered.
- A deployment with no documents gives the fallback.
- A general-knowledge follow-up that the documents do not cover gets the fallback.
- A model reply that cites no extract becomes the fallback.
- A fallback is logged with the question and `cost`, with no sources, and the session accepts another message.
- A failed AI call stays a 502 (already covered).

## Risks
- **The guard can reject a good answer** if the model leaves `used` empty for an answer taken from the extracts.
- **The guard is not proof.** A model could cite an extract and still add outside knowledge. A general-knowledge question needs a manual check against the real model.
- **One threshold for all content.** A value tuned on sample files may not suit another knowledge base.

## Assumptions
- Builds on the WI-097 changes (history and follow-up rewrite), which are not yet committed.
- Tuning needs a working `OPENAI_API_KEY` and makes a small number of paid calls.
- The sample files can be written as part of this work if the team has none to hand.
