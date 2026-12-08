# REQ-030 mock

The chat widget:

```
+------------------------------------------+
| Aria                                 [x] |
+------------------------------------------+
| Aria: I am Aria, please tell me your     |
|       name, also please state your query.|   <- opening prompt: no thumbs
|                                          |
|              You: When does it start?    |   <- visitor: no thumbs
|                                          |
| Aria: The course begins in May.          |
|       Source: courses.md                 |
|       [👍 selected] [👎]                 |   <- rated up
|                                          |
|              You: Is there parking?      |
|                                          |
| Aria: I couldn't find that in our        |
|       documents.                         |
|       [👍] [👎]                          |   <- not rated: feedback null
+------------------------------------------+
| Type a message...                 [Send] |
+------------------------------------------+
```

The value of one assistant message:

```
          click up                 click down
  null ------------> up      null ------------> down

                     up <------------------> down
                          click the other

  click the selected thumb --> no change
  never back to null
```
