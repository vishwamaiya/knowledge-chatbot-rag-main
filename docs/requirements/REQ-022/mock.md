# REQ-022 mock: Create deployment

```
+--------------------------------------------------+
|  Create deployment                               |
+--------------------------------------------------+
|  Persona name *                                  |
|  [ Aria                                        ] |
|                                                  |
|  Persona system prompt *                         |
|  [ You are Aria, a friendly support assistant  ] |
|  [ for Acme. Answer only from the documents.   ] |
|                                                  |
|  Max history turns        10   (default)         |
|  Rate limit per minute    10   (default)         |
|                                                  |
|                         [ Cancel ] [ Create ]    |
+--------------------------------------------------+
                      |
                      v  (Create)
+--------------------------------------------------+
|  Deployment created                              |
|  Persona: Aria                                   |
|  Embed key: emb_7f3a9c...  [Copy]                |
|  Knowledge base: empty (upload documents next)   |
+--------------------------------------------------+

Error: missing persona name/prompt -> inline message,
       no deployment created.
```
