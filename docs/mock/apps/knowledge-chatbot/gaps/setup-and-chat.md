# Gaps: Create a deployment and chat with it

1. **Admin sign-in.** The scope matrix lists Admin Authentication (CHAT-025). The functional requirements say the company is the only user, there is no visitor login, and they do not describe an admin login. The mock shows a "Not defined" alert on an "Admin sign-in" link in S01.
2. **Screen list.** `Knowledge_Chatbot_20_Screens.md` details only screens 01-05 and says "remaining screens through 20". It also describes a login-based enterprise app (Landing, Login, Dashboard, Analytics, Logout), which conflicts with the functional requirements and the intent (no visitor login, no company usage dashboard in MVP). The walkthrough follows the functional requirements and the intent. Screens S01-S07 use codes made for this walkthrough, as the spec has none for them.
3. **Embed snippet.** The spec says the widget embeds using the embed key only; the snippet format is not defined. S04 shows a "Not defined" alert on "Copy embed code".
4. **Upload rejection message.** The spec says to reject large or other-type files "with a clear error message" but gives no wording. S03 shows "Only .txt and .md files are accepted." as a placeholder. The 10 KB size-limit message is not shown.
5. **"I don't know" feedback.** Whether that answer shows thumbs up/down is not defined (S07 alert and a step-level alert).
6. **Deployment created to upload.** REQ-022 shows "empty (upload documents next)"; how the admin reaches upload from there is not specified. The mock uses an "Upload documents" button.
7. **Create validation.** REQ-022 requires an inline error for a missing persona name or prompt but gives no wording; the mock only describes it in a note.

## Walkthrough notes (not spec gaps)
- The visitor's first message combines the name and the question, as the opening prompt allows ("one prompt, not a multi-step form").
- The sample answer is a paraphrase, as the functional requirements require.
- S03 shows the upload result (three indexed files and one rejected) already, because a step cannot change the screen it leaves.
- Rate limiting (429 "please wait") is not part of this tour.
