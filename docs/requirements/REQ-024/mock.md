# REQ-024 mock: Re-upload a document

Message wording is illustrative.

```
+--------------------------------------------------------------+
|  Documents                                      [ Upload ]   |
+--------------------------------------------------------------+
|  File            Version   Status                            |
|  faq.md          v1        Indexed              [ Replace ]  |
|  courses.txt     v2        Indexed              [ Replace ]  |
+--------------------------------------------------------------+
          |                                   |
          | Replace on faq.md                 | Upload a file named faq.md
          v                                   v
+--------------------------------------------------------------+
|  Re-upload faq.md                                            |
|  .txt or .md, up to 10 KB.                                   |
|  If this re-upload fails, faq.md stops being used for        |
|  answers until a re-upload succeeds.                         |
+--------------------------------------------------------------+
          |
          v
Success:
|  faq.md          v2        Indexed              [ Replace ]  |

Rejected or failed:
|  faq.md          v1        Not used in answers  [ Replace ]  |
|  Error: file is larger than the 10 KB limit. faq.md is not   |
|  used for answers until it is successfully re-uploaded.      |
```

Flow:

```
Replace on a document ----------------------+
Normal upload, filename matches a document -+--> target document
                                                   |
        type .txt/.md? size <= 10 KB? name free? --no--+
                                                   | yes
        re-chunk and re-embed this document --fail-----+
                                                   | ok          |
        version + 1, old chunks removed,                         v
        new chunks stored                        remove old chunks, keep record
                 |                               and version, show error
                 v                                               |
        next message uses new content            next message ignores this document
```

Chat, session already in progress:

```
Visitor: When does the course start?
Bot:     (answer from faq.md v1)
            --- company re-uploads faq.md successfully ---
Visitor: When does the course start?
Bot:     (answer from faq.md v2, cites faq.md)
```
