# TC-069: Visitor can rate a reply up or down and change the rating

Requirement: REQ-030 · Work item: WI-101

## Automated tests

| Where | Command |
|---|---|
| `apps/api` | `python -m pytest tests/chat` (add `--no-cov` when running only this folder) |
| `apps/web` | `npx jest tests/widget` |

Both must pass with no failures.

## Manual check in a browser

Setup: the API and web app running locally with `OPENAI_API_KEY` set, one deployment with an uploaded `.md` document, and the widget embedded with its embed key. Read `messages.feedback` from the database to confirm what was saved.

| # | Steps | Expected |
|---|---|---|
| 1 | Open the widget. | The opening prompt has no thumbs. |
| 2 | Send only a name. | The greeting has a thumbs up and a thumbs down, neither selected. The visitor's message has none. |
| 3 | Ask a question the document answers. | The answer, below its sources, has both thumbs, neither selected. |
| 4 | Ask a question the document cannot answer. | The reply "I couldn't find that in our documents." has both thumbs. |
| 5 | Leave all replies unrated and read the database. | `feedback` is null on every message. |
| 6 | Click thumbs up on the answer from step 3. | Thumbs up shows as selected; that message has `up`; all others are still null. |
| 7 | Click thumbs down on the same answer. | Only thumbs down shows as selected; the message has `down`. |
| 8 | With the browser's network panel open, click the selected thumbs down again. | No request is sent; the selection and `down` stay. |
| 9 | Click thumbs up on the reply from step 4. | It has `up`; the answer from step 3 still has `down`. |
| 10 | Stop the API, then click thumbs up on the answer from step 3. | "Your rating was not saved. Please try again." appears; thumbs down stays selected; the database still has `down`. |
| 11 | Start the API and click thumbs up again. | Thumbs up is selected, the message has `up` and the notice is gone. |
| 12 | Close and reopen the widget. | Only the new opening prompt is shown, with no thumbs. The earlier values are still in the database. |

## Refusals (covered by the API tests)
Each is refused and changes no `feedback` value:

| Request | Status |
|---|---|
| A visitor's own message | 404 |
| A reply from another session | 404 |
| Another deployment's embed key | 404 |
| An unknown embed key, session or message | 404 |
| `feedback` that is not `up` or `down`, including null | 422 |

## Pass criteria
The automated tests pass and every manual step gives the expected result.
