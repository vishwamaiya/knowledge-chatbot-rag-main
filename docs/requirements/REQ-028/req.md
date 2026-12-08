# REQ-028: Visitor gets an I-don't-know answer when the documents do not support one

Decision: DEC-061 · Feature: FEAT-724 · Project: knowledge-chatbot

## Purpose
A visitor is told that the bot could not find the answer in the documents, instead of getting a guess (source: functional_requirements.md, sections 4.2 step 7 "Fallback", 5, 8 and 9).

## Behaviour

### When the bot does not know
The bot replies "I couldn't find that in our documents." when the retrieved chunks do not confidently support an answer:
- the deployment has no chunks to search;
- the best-matching chunk's similarity score is below `MIN_RELEVANCE_SCORE`; or
- the score reaches the threshold but the retrieved extracts do not answer the question.

A score equal to the threshold is not below it.

### No outside knowledge
- The bot never answers from general knowledge outside this deployment's documents.
- This applies to every visitor message that asks something, including follow-ups. An earlier turn of the session is not a source of facts (REQ-027).

### The reply
- It names no source documents.
- It is logged like any other answer, with the question and the `cost` of the AI calls made for it, and no sources (REQ-026).
- The session continues: the visitor can ask another question.

### Not an "I don't know"
- A first message that gives only a name is greeted and asked for a question (REQ-025).
- A failed AI call is reported as an error, not as "I couldn't find that in our documents."

### Threshold
- `MIN_RELEVANCE_SCORE` is a constant in config.
- The starting value is picked by testing against sample questions, both ones the documents answer and ones they do not.
- The README states the chosen value and the knowledge base it was tested with. Until the instructor's shared set is provided, that is the team's own sample `.txt`/`.md` files within the upload limits.

## Acceptance criteria
- [ ] A question the documents cannot answer gets "I couldn't find that in our documents."
- [ ] When the best-matching chunk scores below `MIN_RELEVANCE_SCORE`, the bot gives that reply.
- [ ] A deployment with no documents gives that reply to a question.
- [ ] A general-knowledge question that the documents do not cover is not answered, including when asked as a follow-up.
- [ ] The reply names no source documents.
- [ ] The question, reply and `cost` are logged, with no sources.
- [ ] `MIN_RELEVANCE_SCORE` is a constant in config.
- [ ] The README states the chosen `MIN_RELEVANCE_SCORE`, matching config, and the knowledge base it was tested with.

## Questions
No questions were recorded in KNM.

## Out of scope
- A per-deployment threshold, or a screen or API field to change it.
- A custom fallback message per deployment or persona.
- Handing the visitor over to a person.
- Thumbs up and down (REQ-030).
- Rate limiting (REQ-031).
