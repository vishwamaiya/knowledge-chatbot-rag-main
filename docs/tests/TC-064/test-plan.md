# TC-064: Open the embedded widget and get the combined name-and-query prompt

Requirement: REQ-025 · Work item: WI-095 · Project: knowledge-chatbot

## Scope
The chat widget on a plain HTML page: embedding, opening, the first reply, closing and reopening, and invalid keys, as described in REQ-025, its mock and the WI-095 plan.

Out of scope: answer content and citations (REQ-026), follow-up questions (REQ-027), "I don't know" (REQ-028), feedback (REQ-030), rate limiting (REQ-031).

## Preconditions
- The API is running against a test database with a valid `OPENAI_API_KEY`. S3 to S6 call OpenAI and cost money.
- Deployment D1 has persona name "Aria" and a distinctive persona system prompt, and holds an indexed `faq.md` containing "Courses start in May."
- The tester can inspect `chat_sessions` and `messages`, set `deleted_at` on a deployment or company, and use the browser's developer tools.
- The widget script and the test page are served from **different origins**.

## Setup
Preferred: a deployed or preview environment where Hosting serves `widget.js` and `/api`.

Local alternative: run `npm run build:web`; in `apps/web`, run `npx vite preview` with `API_PROXY_TARGET` set to the API; serve the test page from another port. The preview server may answer cross-origin preflights itself, so run S2 on a deployed environment before relying on the local result.

Test page, with nothing else on it that the widget needs:

```html
<!doctype html>
<html>
  <body>
    <h1>Company website</h1>
    <script src="https://<host>/widget.js" data-embed-key="<D1 embed key>"></script>
  </body>
</html>
```

## Scenarios

### S1. The button appears
1. Open the test page.

Expected:
- A floating **Chat** button appears and the panel is closed.
- No chat session is created and no request is sent to `/chat/sessions`.

### S2. Opening starts a session with the combined prompt
1. Select **Chat**.

Expected:
- No sign-in is asked for.
- One new `chat_sessions` row exists for D1, with `visitor_name` empty.
- The header shows "Aria".
- The first message is exactly: "I am Aria, please tell me your name, also please state your query."
- There is one message box and **Send**, with no separate name field or form.
- No request is blocked by the browser (no CORS error in the console).
- No response contains the persona system prompt.

### S3. Name and question
1. Open a new panel and send "I'm Priya. When do courses start?"

Expected: `visitor_name` is "Priya" and the question is answered (May). The stored user message is the full text as typed.

### S4. Question only
1. Open a new panel and send "When do courses start?"
2. Open another and send "When does Professor Rao's course start?"

Expected: both are treated as questions and `visitor_name` stays empty. "Rao" is not saved as the visitor's name. The bot does not ask for a name.

### S5. Name only
1. Open a new panel and send "Priya".
2. Then send "When do courses start?"

Expected:
- Step 1: `visitor_name` is "Priya"; the bot greets Priya by name and asks for the question.
- Step 2: the question is answered. The bot does not ask for the name again.

### S6. Neither, and a name given later
1. Open a new panel and send "hello".
2. Then send "My name is Sam."

Expected: step 1 gets a reply as to a question and `visitor_name` stays empty. After step 2 it is still empty, because only the first message is read for a name.

### S7. Close and reopen, reload, return
1. Hold a short conversation, close the panel with **×** and select **Chat** again.
2. Reload the page and open the panel.
3. Close the browser tab, open the page again and open the panel.

Expected, each time: a new session row, only the opening prompt, and no earlier messages. The widget adds no cookie, local storage or session storage entry.

### S8. Unknown and deleted keys
Run each on a freshly loaded page:
1. An embed key that does not exist.
2. The script tag with no `data-embed-key`.
3. The key of a soft-deleted deployment.
4. The key of a deployment whose company is soft-deleted.

Expected, each time: the **Chat** button appears; the panel header is "Chat" and says "Chat is unavailable."; the message box and **Send** are disabled; no session row is created.

### S9. Deployment removed during a visit
1. Open a panel, then soft-delete the deployment and send a message.

Expected: "Chat is unavailable." appears, input is disabled and no message is stored. Restore the deployment afterwards.

### S10. Failed reply
1. Open a panel, restart the API with an invalid `OPENAI_API_KEY`, and send "I'm Priya. When do courses start?"
2. Restore the key, restart the API and select **Send** again.

Expected:
- Step 1: a message says it was not answered, the typed text stays in the box, and neither a message nor a name is stored.
- Step 2: the question is answered in the same session and `visitor_name` is "Priya".

### S11. Page and message safety
1. Add strong page styles to the test page, such as `* { color: red; font-size: 30px; }` and `button { display: none; }`.
2. Open the panel and send `<img src=x onerror=alert(1)>`.

Expected: the widget looks and works as before. The text is shown literally and no script runs.

## Pass criteria
S1 to S11 meet their expected results. S3 to S6 depend on the model: if a name result is wrong, record the exact input and count it as a failure.

## Traceability
| Acceptance criterion (REQ-025) | Scenarios |
|---|---|
| One script tag with a valid key shows a floating chat button | S1 |
| Selecting it opens the panel and starts a session with no login | S2 |
| The first message is the combined prompt with the persona name | S2 |
| Name and question: name saved, question answered | S3 |
| Question only: answered, `visitor_name` empty | S4 |
| Name only: name saved, greeting and request for the question | S5 |
| Close and reopen, or reload, starts a fresh session | S7 |
| Unknown or deleted key: unavailable, disabled, no session | S8, S9 |

S6, S10 and S11 cover behaviour from the requirement's other rules and the WI-095 plan.
