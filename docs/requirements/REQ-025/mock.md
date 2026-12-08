# REQ-025 mock: embedded chat widget

```
Company page (plain HTML)
  <script src="…widget script…" data-embed-key="EMBED_KEY"></script>

 CLOSED                          OPEN
+---------------------------+   +---------------------------+
|  Company website          |   |  Company website          |
|                           |   |    +---------------------+|
|                           |   |    | {persona_name}    X ||
|                           |   |    +---------------------+|
|                           |   |    | Bot: I am           ||
|                           |   |    | {persona_name},     ||
|                           |   |    | please tell me your ||
|                           |   |    | name, also please   ||
|                           |   |    | state your query.   ||
|                           |   |    +---------------------+|
|                  ( Chat ) |   |    | [ Your message ] Send|
+---------------------------+   +---------------------------+

 NAME ONLY                       INVALID OR DELETED KEY
+---------------------------+   +---------------------------+
| {persona_name}          X |   | Chat                    X |
| Bot: I am ... your query. |   |                           |
| You: Priya                |   |  Chat is unavailable.     |
| Bot: (greets Priya and    |   |                           |
|      asks for the query)  |   |                           |
| [ Your message ]     Send |   | [ disabled ]         Send |
+---------------------------+   +---------------------------+

Flow
  click button -> new session -> opening prompt -> first reply
       |                                            |- name + question: save name, answer
       |                                            |- question only:   answer
       |                                            '- name only:       save name, greet, ask
       '- bad key: "Chat is unavailable", no session
  close / reload -> next open starts a new, empty session
```
