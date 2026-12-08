# REQ-025: Visitor can open the embedded widget and get the combined name-and-query prompt

Decision: DEC-058 · Feature: FEAT-721 · Project: knowledge-chatbot

## Purpose
A visitor on a company's website can open a chat widget and start talking without signing in. The bot opens with one prompt that asks for the visitor's name and query together (source: functional_requirements.md, sections 4.1 step 3 and 4.2 steps 5, 6 and 8).

## Behaviour

### Embedding
- The company adds one script tag to a plain HTML page. The deployment's embed key is a data attribute of that tag.
- The embed key is the only deployment-specific value the company supplies. The page needs no framework, build step or other markup.
- The script adds a floating chat button to the page. Selecting it opens the chat panel; the panel can be closed again.

### Opening the widget
1. Each time the panel is opened, a new `ChatSession` is started for the deployment named by the embed key. There is no login.
2. The panel is headed with the deployment's persona name.
3. The bot's first message is: "I am {persona_name}, please tell me your name, also please state your query."
4. It is a single prompt answered in the normal message box. There is no separate name field and no multi-step form.

### The first reply
| The visitor's first message holds | Result |
|---|---|
| A name and a question | The name is saved in `visitor_name` and the question is answered |
| A question only | `visitor_name` stays empty and the question is answered |
| A name only | The name is saved in `visitor_name`; the bot greets the visitor by name and asks for the question |

- The AI extracts the name from the first message, and only when a name is clearly given. Otherwise `visitor_name` stays empty.
- Giving a name is optional. The bot does not ask for it again.
- A message with neither a name nor a recognisable question is treated as a question.

### Closing and reopening
Closing the panel ends the visit. Reopening it, reloading the page or returning later starts a new session with an empty conversation, the opening prompt and no memory of earlier visits.

### Invalid embed key
If the embed key is unknown, or its deployment or company has been deleted, the chat button still appears. The opened panel says that chat is unavailable, the message box is disabled and no session is created.

## Acceptance criteria
- [ ] A plain HTML page with the one script tag and a valid embed key shows a floating chat button.
- [ ] Selecting the button opens the panel and starts a new `ChatSession` with no login.
- [ ] The first message is the combined prompt with the deployment's persona name in it.
- [ ] A first reply with a name and a question saves the name and answers the question.
- [ ] A first reply with only a question is answered, and `visitor_name` stays empty.
- [ ] A first reply with only a name saves the name, and the bot greets the visitor and asks for the question.
- [ ] Closing and reopening the panel, or reloading the page, starts a fresh session that shows no earlier messages.
- [ ] An unknown or deleted deployment's key shows the unavailable message, with input disabled and no session created.

## Questions
No questions were recorded in KNM. These were asked and answered while finalizing:

| Question | Answer |
|---|---|
| What does the company paste into its page? | One script tag with the embed key as a data attribute; it adds a floating chat button that opens the panel. |
| How does the name get into `visitor_name`? | The AI extracts it from the first message if one is clearly given, otherwise it stays empty. |
| What if the first reply holds only a name? | The bot greets the visitor by name and asks for the question. |
| What does the visitor see with an invalid or deleted key? | The widget opens and says chat is unavailable; input is disabled. |

## Out of scope
- Content and citation of answers (REQ-026).
- Follow-up questions that rely on earlier turns (REQ-027).
- The "I don't know" answer (REQ-028).
- Thumbs up and down (REQ-030).
- Rate limiting (REQ-031).
- Visitor sign-in and memory across visits.
- A screen that shows or copies the script tag for the company.
