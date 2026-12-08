# REQ-031 mock

The chat widget after the limit is reached:

```
+------------------------------------------+
| Aria                                 [x] |
+------------------------------------------+
|        ... earlier messages ...          |
|              You: When does it start?    |   <- 10th message in 60s: answered
| Aria: The course begins in May.          |
|       Source: courses.md                 |
|       [👍] [👎]                          |
|                                          |
|  (!) You're sending messages quickly.    |
|      Please wait a moment and try again. |
+------------------------------------------+
| Is there parking?                 [Send] |   <- refused text stays in the box
+------------------------------------------+
```

What happens to each message:

```
visitor presses Send
        |
accepted messages of this session in the last 60s
        |
        +-- fewer than rate_limit_per_minute --> counted, stored, answered
        |
        '-- otherwise --> HTTP 429
                          not counted, not stored, no AI call, no cost
                          widget: wait message, text kept in the box
                          visitor presses Send again later
```
