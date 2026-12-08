# REQ-028 mock

```
+------------------------------------------+
| {persona_name}                       [x] |
+------------------------------------------+
|                 What is the capital of   |
|                 France?            (you) |
|                                          |
| (bot) I couldn't find that in our        |
|       documents.                         |
|       (no "Sources:" line)               |
+------------------------------------------+
| [ Type a message...             ] [Send] |
+------------------------------------------+
```

```
visitor question
      |
      v
search this deployment's chunks
      |
      v
no chunks, or best score < MIN_RELEVANCE_SCORE? --yes--> "I couldn't find that in our documents."
      | no
      v
answer from the extracts only
      |
      v
extracts answer the question? --no--> "I couldn't find that in our documents."
      | yes
      v
answer + Sources
```
