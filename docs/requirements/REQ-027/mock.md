# REQ-027: Follow-up questions

The widget looks the same as before; only the answers to follow-ups change.

```
+------------------------------------------+
| Ava                                  [x] |
+------------------------------------------+
|        You: Tell me about the Python     |
|             course.                      |
|                                          |
| Ava: It is a beginner course that ...    |
|      Sources: python-course.md           |
|                                          |
|        You: What are the sample          |
|             projects?                    |
|                                          |
| Ava: In the Python course you build ...  |
|      Sources: python-course.md           |
+------------------------------------------+
| Type a message...                 [Send] |
+------------------------------------------+
```

Flow:

```
new message
   |
   v
load this session's last max_history_turns pairs   (all messages stay stored)
   |
   v
use recent turns to work out what is being asked
   |
   v
search this deployment's chunks only
   |
   v
AI: chunks + capped history + question --> answer + used extracts
   |
   v
log question, answer, used documents, cost
```
