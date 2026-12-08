# TC-066: Follow-up questions resolve against capped session history

Requirement: REQ-027 · Work item: WI-097 · Project: knowledge-chatbot

## Scope
Follow-up questions in the chat widget: how they are understood, the history cap, what is stored, session isolation, sources, cost and failed AI calls, as described in REQ-027, its mock and the WI-097 plan.

Out of scope: a screen or API field for `max_history_turns`, when the bot says it does not know (REQ-028), feedback (REQ-030), rate limiting (REQ-031), memory across visits.

## Preconditions
- The API is running against a test database with a valid `OPENAI_API_KEY`. S1 to S7 call OpenAI and cost money.
- The widget is on a test page, set up as in TC-064.
- The tester can inspect and edit `deployments`, `messages`, `message_sources` and `documents`.
- Deployment D1 (persona "Ava", `max_history_turns` left as created) holds these indexed documents:

| File | Content |
|---|---|
| `python-course.md` | "The Python course is for beginners and runs for eight weeks. Its sample projects are a budget tracker and a quiz game." |
| `design-course.md` | "The design course covers layout and colour and runs for six weeks. Its sample projects are a poster and a mobile app mock-up." |

In every scenario, first send a name ("Sam") in a new panel, then follow the steps.

## Scenarios

### S1. A follow-up resolves to the course just asked about
1. Ask "Tell me about the Python course."
2. Ask "What are the sample projects?"
3. In a new panel, ask "Tell me about the design course.", then "What are the sample projects?"

Expected:
- Step 2 names the budget tracker and the quiz game, not the design projects, with "Sources: python-course.md".
- Step 3 names the poster and the app mock-up, not the Python projects, with "Sources: design-course.md".

### S2. A follow-up that refers back with a pronoun, and a change of subject
1. Ask "Tell me about the Python course."
2. Ask "How long does it run?"
3. Ask "How long does the design course run?"
4. Ask "And what are its sample projects?"

Expected: step 2 says eight weeks. Step 3 says six weeks, not carried over from the Python course. Step 4 gives the design projects. Each answer names only the document of the course it is about.

### S3. A question that stands on its own
1. Ask "Tell me about the Python course."
2. Ask "What does the design course cover?"
3. Ask "What is the capital of France?"

Expected: step 2 is answered about the design course only. Step 3 replies "I couldn't find that in our documents." with no "Sources:" line.

### S4. Facts come from the current documents, not from earlier replies
1. Ask "How long does the Python course run?" and read "eight weeks".
2. Without closing the panel, re-upload `python-course.md` with "ten weeks" in place of "eight weeks".
3. Ask "How long was that again?"
4. Restore the original file.

Expected: step 3 says ten weeks and names `python-course.md`. If it says eight weeks, record it as a failure: the WI-097 plan notes that the prompt cannot guarantee this.

### S5. Older pairs drop out
1. Set D1's `max_history_turns` to 1 in the database.
2. In a new panel, ask "Tell me about the Python course.", then "What is the capital of France?", then "What are its sample projects?"
3. Inspect the session's messages.
4. Set `max_history_turns` back to 10.

Expected:
- The last answer does not settle on the Python course as the one meant: only the pair about France was sent. It may say it does not know, ask which course, or list both courses.
- Step 3: all eight messages of the session (including the name and the greeting) are stored with their original text.

### S6. Nothing carries across visits
1. Ask "Tell me about the Python course."
2. Close the panel, open it again, send "Sam" and ask "What are its sample projects?"
3. Repeat step 1, reload the page, and repeat the question from step 2.

Expected: in steps 2 and 3 the answer does not settle on the Python course. Each visit has its own `session_id` in `messages`.

### S7. What is logged
1. Run S1 steps 1 and 2 in a new session and inspect the database.

Expected:
- The `user` messages hold the questions as typed ("What are the sample projects?", not a rewritten form).
- Each `assistant` message holds the answer shown and a `cost` above zero.
- `message_sources` for the follow-up holds only `python-course.md`.
- The cost is not shown in the widget and is not in the API response.

### S8. Failed AI call on a follow-up
1. Ask "Tell me about the Python course."
2. Restart the API with an invalid `OPENAI_API_KEY` and ask "What are the sample projects?"
3. Restore the key, restart the API and select **Send** again.

Expected: step 2 says the message was not answered, keeps the typed text and stores no message. Step 3 answers about the Python course.

### S9. Automated checks
1. In `apps/api`, run `python -m pytest tests/chat` with the project's virtual environment.

Expected: all tests pass. They cover what S1 to S8 cannot see from outside: the exact turns given to both AI calls, their order, the default of 10 pairs and a smaller cap, no turns from another session, `cost` as the total of the rewrite, embedding and answer calls, and a failed rewrite storing nothing. A coverage threshold warning from running part of a suite is not a failure.

## Pass criteria
S1 to S9 meet their expected results. S1 to S6 depend on the model: on a failure, record the questions, answers and sources of the whole session.

## Traceability
| Acceptance criterion (REQ-027) | Scenarios |
|---|---|
| A follow-up after a course question is answered for that course | S1, S2 |
| Only the last `max_history_turns` pairs are sent to the model | S5, S9 |
| A deployment with no other value set uses 10 pairs | S9 |
| All messages stay stored, unchanged | S5, S9 |
| No history from another session is sent | S6, S9 |
| A follow-up is answered only from this deployment's documents and names those used | S1, S4, S7 |
| Every assistant message's `cost` includes all AI calls | S7, S9 |

S3 covers the rule that an independent question is answered on its own terms, and S8 the rule that a failed message is not stored.
