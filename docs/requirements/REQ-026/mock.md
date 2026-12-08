# REQ-026: Answer with sources

```
+------------------------------------------+
| Ava                                  [x] |
+------------------------------------------+
| Ava: I am Ava, please tell me your name, |
|      also please state your query.       |
|                                          |
|            You: I'm Sam. Can I get my    |
|                 money back?              |
|                                          |
| Ava: Yes. You can ask for a refund       |
|      within the period our policy allows,|
|      as long as you have your receipt.   |
|      Sources: refunds.md                 |
|                                          |
+------------------------------------------+
| Type a message...                 [Send] |
+------------------------------------------+
```

Flow:

```
question
   |
   v
embed question --> search this deployment's chunks only
   |
   v
AI: paraphrased answer + which extracts it used
   |
   v
log question, answer, used documents, cost
   |
   v
widget: answer + "Sources: <file names>"
```
