# REQ-022: Company can create a deployment with a persona

Decision: DEC-055 · Feature: FEAT-718 · Project: knowledge-chatbot

## Purpose
A company needs a configured chatbot deployment it can embed on its site. Each deployment has one fixed persona and one knowledge base, and is identified publicly by an embed key (source: functional_requirements.md, section "Deployment"; scope items CHAT-002 and CHAT-003).

## Behaviour
1. The company submits a persona name and a persona system prompt.
2. The system creates a `Deployment` owned by that company with:
   - `persona_name` and `persona_system_prompt` as submitted
   - a generated, unique `embed_key`
   - `max_history_turns` = 10 (default)
   - `rate_limit_per_minute` = 10 (default)
3. The embed key is shown to the company so it can embed the widget with that key alone.
4. A deployment has exactly one persona and one knowledge base. The persona is fixed for the deployment and cannot be changed or switched at chat time (by visitors or chat requests).
5. The knowledge base for the deployment is populated by document upload, which is covered by separate requirements; this requirement only creates the deployment.

## Validation
- `persona_name` and `persona_system_prompt` are required and must be non-empty; otherwise the request is rejected with a validation error and nothing is created.
- `embed_key` is never taken from client input; it is always generated and must be unique across all deployments.

## Acceptance criteria
- [ ] A deployment can be created with a persona name and persona system prompt.
- [ ] The created deployment has a unique embed key.
- [ ] Two deployments never share an embed key.
- [ ] A deployment has exactly one persona and one knowledge base.
- [ ] The persona cannot be changed at chat time.
- [ ] A new deployment has `max_history_turns` = 10 and `rate_limit_per_minute` = 10 unless otherwise set.
- [ ] Missing persona name or system prompt is rejected with no deployment created.

## Questions
None were raised for this requirement; no answers shape the text.

## Out of scope
Document upload and indexing, chat behaviour, history trimming and rate limiting enforcement (defaults are only stored here).
