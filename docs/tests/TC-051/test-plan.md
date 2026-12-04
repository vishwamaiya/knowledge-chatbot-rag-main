 feature/WI-084-create-deployment
# TC-051: Create a deployment with a persona and unique embed key

Requirement: REQ-022 · Work item: none linked · Project: knowledge-chatbot

## Scope
Creating a deployment, as described in REQ-022 and its mock.

Out of scope: document upload and indexing, chat behaviour, history trimming and enforcement of the rate limit.

The chat-time persona check (S10) is deferred, see "Deferred scenario". TC-051 passes on S1 to S9.

## Preconditions
- The application is running against a test database.
- A company account (Company A) exists and can create deployments. A second company account (Company B) exists for the uniqueness check.
- The tester can inspect the stored `Deployment` records.

## Test data
| Field | Value |
|---|---|
| Persona name | `Aria` |
| Persona system prompt | `You are Aria, a friendly support assistant for Acme. Answer only from the documents.` |

## Scenarios

### S1. Create a deployment with a persona
1. As Company A, open "Create deployment".
2. Enter the persona name and persona system prompt from the test data.
3. Select **Create**.

Expected:
- The deployment is created and a confirmation shows the persona name `Aria`.
- Exactly one new `Deployment` record exists, owned by Company A.
- `persona_name` and `persona_system_prompt` match the submitted values.

### S2. Embed key is generated and shown
1. Complete S1.
2. Read the embed key on the confirmation screen and copy it with **Copy**.
3. Inspect the stored record.

Expected:
- A non-empty embed key is shown.
- The copied value is the full key and equals the stored `embed_key`.

### S3. Default limits
1. Complete S1 without setting any limits.
2. Inspect the form and the stored record.

Expected:
- The form shows 10 as the default for max history turns and for rate limit per minute.
- The stored record has `max_history_turns` = 10 and `rate_limit_per_minute` = 10.

### S4. Embed keys are unique
1. As Company A, create two deployments with identical persona name and system prompt.
2. As Company B, create a deployment with the same values.
3. Compare the three embed keys.
4. Attempt to store a deployment whose `embed_key` duplicates an existing one (direct data-layer test).

Expected:
- All three deployments are created and their embed keys differ from each other.
- The duplicate key is refused, and no two records share an `embed_key`.

### S5. Embed key cannot be supplied by the client
1. Send a create request with valid persona fields plus an `embed_key` value chosen by the tester.
2. Repeat, supplying the `embed_key` of an existing deployment.
3. Inspect the results and stored records.

Expected:
- The supplied value is never used as the new deployment's key. If a deployment is created, its key is system generated.
- The existing deployment is unchanged.

### S6. Missing persona name
1. Note the number of `Deployment` records.
2. Submit the form with the persona name left empty and a valid system prompt.
3. Send a create request that omits `persona_name` entirely.

Expected:
- Each attempt is rejected with a validation error; the form shows an inline message.
- The number of records is unchanged.

### S7. Missing persona system prompt
1. Note the number of `Deployment` records.
2. Submit the form with a valid persona name and an empty system prompt.
3. Send a create request that omits `persona_system_prompt` entirely.

Expected:
- Each attempt is rejected with a validation error; the form shows an inline message.
- The number of records is unchanged.

### S8. Both persona fields missing
1. Note the number of `Deployment` records.
2. Submit the form with both fields empty.

Expected:
- The request is rejected with a validation error and no record is created.

### S9. One persona and one knowledge base
1. Complete S1.
2. Inspect the deployment, its persona fields and its knowledge base association.

Expected:
- The deployment has one persona (one name and one system prompt) and one knowledge base.
- The new knowledge base is empty.
- The data model and create request offer no way to attach a second persona or a second knowledge base to the deployment.
- Two different deployments do not share a knowledge base.

## Acceptance criteria coverage
| Acceptance criterion | Scenarios |
|---|---|
| Created with persona name and system prompt | S1 |
| Created deployment has a unique embed key | S2, S4 |
| Two deployments never share an embed key | S4, S5 |
| Exactly one persona and one knowledge base | S9 |
| Persona cannot be changed at chat time | **Not verified by TC-051** (S10 deferred) |
| Defaults of 10 and 10 | S3 |
| Missing name or prompt rejected, nothing created | S6, S7, S8 |

## Deferred scenario
S10 is not run as part of TC-051: there is no chat endpoint yet, and no chat requirement is approved, so it cannot have its own test case. When a chat requirement (REQ-025 or REQ-026) is approved, move this scenario into a test case for it. Until it passes there, the REQ-022 criterion "the persona cannot be changed at chat time" is unverified.

### S10. Persona cannot be changed at chat time
Requires a chat endpoint that accepts the embed key.

1. Create a deployment as in S1.
2. Send a chat request with its embed key and extra fields attempting to set a different persona name and system prompt.
3. Send a chat message asking the assistant to switch to another persona.
4. Inspect the stored record and the persona configuration used for the requests.

Expected:
- The extra fields are ignored or the request is rejected.
- The stored `persona_name` and `persona_system_prompt` are unchanged.
- Each processed request uses the stored persona; no visitor input replaces it.

## Notes
- No work item was linked, so this plan names no specific routes, status codes or file paths.
- REQ-022 requires the persona fields to be non-empty but does not say whether whitespace-only values count as empty. This plan does not assert either behaviour.
- REQ-022 does not describe overriding the default limits at creation, so no override scenario is included.
=======
# TC-051: Create a deployment with a persona and unique embed key

Requirement: REQ-022 · Work item: none linked · Project: knowledge-chatbot

## Scope
Creating a deployment, as described in REQ-022 and its mock.

Out of scope: document upload and indexing, chat behaviour, history trimming and enforcement of the rate limit.

The chat-time persona check (S10) is deferred, see "Deferred scenario". TC-051 passes on S1 to S9.

## Preconditions
- The application is running against a test database.
- A company account (Company A) exists and can create deployments. A second company account (Company B) exists for the uniqueness check.
- The tester can inspect the stored `Deployment` records.

## Test data
| Field | Value |
|---|---|
| Persona name | `Aria` |
| Persona system prompt | `You are Aria, a friendly support assistant for Acme. Answer only from the documents.` |

## Scenarios

### S1. Create a deployment with a persona
1. As Company A, open "Create deployment".
2. Enter the persona name and persona system prompt from the test data.
3. Select **Create**.

Expected:
- The deployment is created and a confirmation shows the persona name `Aria`.
- Exactly one new `Deployment` record exists, owned by Company A.
- `persona_name` and `persona_system_prompt` match the submitted values.

### S2. Embed key is generated and shown
1. Complete S1.
2. Read the embed key on the confirmation screen and copy it with **Copy**.
3. Inspect the stored record.

Expected:
- A non-empty embed key is shown.
- The copied value is the full key and equals the stored `embed_key`.

### S3. Default limits
1. Complete S1 without setting any limits.
2. Inspect the form and the stored record.

Expected:
- The form shows 10 as the default for max history turns and for rate limit per minute.
- The stored record has `max_history_turns` = 10 and `rate_limit_per_minute` = 10.

### S4. Embed keys are unique
1. As Company A, create two deployments with identical persona name and system prompt.
2. As Company B, create a deployment with the same values.
3. Compare the three embed keys.
4. Attempt to store a deployment whose `embed_key` duplicates an existing one (direct data-layer test).

Expected:
- All three deployments are created and their embed keys differ from each other.
- The duplicate key is refused, and no two records share an `embed_key`.

### S5. Embed key cannot be supplied by the client
1. Send a create request with valid persona fields plus an `embed_key` value chosen by the tester.
2. Repeat, supplying the `embed_key` of an existing deployment.
3. Inspect the results and stored records.

Expected:
- The supplied value is never used as the new deployment's key. If a deployment is created, its key is system generated.
- The existing deployment is unchanged.

### S6. Missing persona name
1. Note the number of `Deployment` records.
2. Submit the form with the persona name left empty and a valid system prompt.
3. Send a create request that omits `persona_name` entirely.

Expected:
- Each attempt is rejected with a validation error; the form shows an inline message.
- The number of records is unchanged.

### S7. Missing persona system prompt
1. Note the number of `Deployment` records.
2. Submit the form with a valid persona name and an empty system prompt.
3. Send a create request that omits `persona_system_prompt` entirely.

Expected:
- Each attempt is rejected with a validation error; the form shows an inline message.
- The number of records is unchanged.

### S8. Both persona fields missing
1. Note the number of `Deployment` records.
2. Submit the form with both fields empty.

Expected:
- The request is rejected with a validation error and no record is created.

### S9. One persona and one knowledge base
1. Complete S1.
2. Inspect the deployment, its persona fields and its knowledge base association.

Expected:
- The deployment has one persona (one name and one system prompt) and one knowledge base.
- The new knowledge base is empty.
- The data model and create request offer no way to attach a second persona or a second knowledge base to the deployment.
- Two different deployments do not share a knowledge base.

## Acceptance criteria coverage
| Acceptance criterion | Scenarios |
|---|---|
| Created with persona name and system prompt | S1 |
| Created deployment has a unique embed key | S2, S4 |
| Two deployments never share an embed key | S4, S5 |
| Exactly one persona and one knowledge base | S9 |
| Persona cannot be changed at chat time | **Not verified by TC-051** (S10 deferred) |
| Defaults of 10 and 10 | S3 |
| Missing name or prompt rejected, nothing created | S6, S7, S8 |

## Deferred scenario
S10 is not run as part of TC-051: there is no chat endpoint yet, and no chat requirement is approved, so it cannot have its own test case. When a chat requirement (REQ-025 or REQ-026) is approved, move this scenario into a test case for it. Until it passes there, the REQ-022 criterion "the persona cannot be changed at chat time" is unverified.

### S10. Persona cannot be changed at chat time
Requires a chat endpoint that accepts the embed key.

1. Create a deployment as in S1.
2. Send a chat request with its embed key and extra fields attempting to set a different persona name and system prompt.
3. Send a chat message asking the assistant to switch to another persona.
4. Inspect the stored record and the persona configuration used for the requests.

Expected:
- The extra fields are ignored or the request is rejected.
- The stored `persona_name` and `persona_system_prompt` are unchanged.
- Each processed request uses the stored persona; no visitor input replaces it.

## Notes
- No work item was linked, so this plan names no specific routes, status codes or file paths.
- REQ-022 requires the persona fields to be non-empty but does not say whether whitespace-only values count as empty. This plan does not assert either behaviour.
- REQ-022 does not describe overriding the default limits at creation, so no override scenario is included.
 
