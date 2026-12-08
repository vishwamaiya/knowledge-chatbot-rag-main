# REQ-029 mock

No new screen. The flow of one visitor message:

```
visitor of Company A's deployment asks a question
      |
      v
chunk query: WHERE deployment_id = <Company A's deployment>
      |
      |   Company A chunks  --> searched
      |   Company B chunks  --> never returned by the query
      v
best matches (Company A only)
      |
      v
answer from Company A's documents, or "I couldn't find that in our documents."
```

The automated test:

```
Company A deployment: a document
Company B deployment: a document that matches the question better
      |
      v
ask in Company A's deployment
      |
      v
no Company B chunk retrieved?   yes --> pass
                                no  --> fail  (the case when the filter is removed)
```
