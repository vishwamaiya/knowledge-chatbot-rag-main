# REQ-023 mock: Upload documents

Message wording is illustrative; the requirement is that each rejection is clear about its reason.

```
+------------------------------------------------------------+
|  Upload documents                                          |
+------------------------------------------------------------+
|  Accepted: .txt and .md, up to 10 KB each,                 |
|  up to 100 documents per deployment.                       |
|                                                            |
|  [ Choose files ]                              [ Upload ]  |
+------------------------------------------------------------+
                             |
                             v  (Upload)
+------------------------------------------------------------+
|  File            Size     Version   Result                 |
|  faq.md          4 KB     v1        Indexed                |
|  courses.txt     7 KB     v1        Indexed                |
|  brochure.pdf    6 KB     -         Rejected: only .txt    |
|                                     and .md are accepted   |
|  handbook.md     14 KB    -         Rejected: larger than  |
|                                     the 10 KB limit        |
+------------------------------------------------------------+

Deployment already holds 100 documents:
  notes.txt (new name)  ->  Rejected: limit of 100 documents reached
  faq.md (name exists)  ->  Re-upload of faq.md (REQ-024)
```

Flow per file:

```
file -> name already in this deployment? --yes--> re-upload (REQ-024)
          | no
        type .txt/.md? --no--> reject (type)
          | yes
        size <= 10 KB? --no--> reject (size)
          | yes
        documents < 100? --no--> reject (count)
          | yes
        store Document (v1) -> chunk -> embed
        -> store Chunks against this deployment only
```
