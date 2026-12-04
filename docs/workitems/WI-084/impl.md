# WI-084: Create a deployment with a persona and embed key

Applications: api (primary), web

Requirement: REQ-022 · Decision: DEC-055 · Feature: FEAT-718

## Decisions from Q&A
1. **Company identity:** Firebase Authentication admin login. This work item adds Firebase ID token verification in the API and sign-in in the web app.
2. **Company record:** created automatically on the company's first deployment.

## Approach

### API: Firebase authentication
- The installed `jwt-auth` module accepts only HS256 tokens, and its middleware is global, so it would answer 401 (or 500 when `JWT_SECRET` is unset) to every Firebase token. It must be replaced, not run alongside.
- If the module catalogue offers a Firebase auth module, swap it in with `/knm:manage-module`. Otherwise add `app/auth/firebase.py` and replace the `jwt-auth` registration with it, retiring that module's files, tests and `JWT_SECRET` key and keeping the injection record consistent.
- Verification: RS256 only, keys from Google's securetoken JWKS (cached), `aud` = `FIREBASE_PROJECT_ID`, `iss` = `https://securetoken.google.com/<project id>`, `exp`, `iat` and `sub` required.
- Keep the current contract: no header is anonymous, a bad token is 401, missing configuration is 500 (fail closed), and `request.state.auth` holds `user_id`, so `require_auth`, audit and cache keep working.

### API: company
- One Firebase user is one company. `companies.id` is a UUIDv5 derived from the Firebase `uid`, which keeps the UUID id rule and needs no schema change.
- On the first deployment the company row is inserted if absent, in the same transaction as the deployment. Concurrent first requests must not fail or create two rows.
- `companies.name` comes from the token's `name`, else `email`, else the `uid`.
- A soft-deleted company is rejected with 403.

### API: create deployment
- `POST /deployments`, signed-in only, returns 201.
- Body: `persona_name`, `persona_system_prompt`. Both are required and non-blank after trimming. Unknown fields, including `embed_key` and `company_id`, are rejected with 422.
- The server generates `id` (UUID) and `embed_key` (`emb_` plus a `secrets.token_urlsafe(24)` value), and retries on a unique collision.
- `max_history_turns` and `rate_limit_per_minute` are stored as 10.
- Response: `id`, `persona_name`, `persona_system_prompt`, `embed_key`, `max_history_turns`, `rate_limit_per_minute`, `created_at`.
- No update endpoint is added, so the persona cannot be changed at chat time. The knowledge base is the set of documents belonging to the deployment: one per deployment, empty at creation.
- A rejected request creates neither a deployment nor a company.

### Web
- Add the `firebase` package, an auth provider and an email/password sign-in page with sign-out.
- Pass the current ID token to the existing `setAuthToken` on every Firebase token change.
- Add a signed-in-only "Create deployment" page following the REQ-022 mock: persona name, system prompt, defaults shown read-only, Cancel and Create.
- On success show the persona, the embed key with Copy, and "Knowledge base: empty (upload documents next)". Show validation errors inline.
- Regenerate the typed client from the API's OpenAPI document.

## Files likely affected
- `apps/api/app/auth/`: `firebase.py` (new); `jwt.py`, `middleware.py` replaced or adapted
- `apps/api/app/deployments/` (new): router, request and response models, service
- `apps/api/app/glue/`: `routes.py`, `middleware.py`, `config.py`
- `apps/api/requirements.in`, `requirements.txt` (`pyjwt[crypto]`), `.env.example`, `README.md`
- `apps/api/tests/`: Firebase verification and deployment tests; `tests/modules/jwt-auth/` retired or replaced
- `apps/web/src/auth/`, `apps/web/src/deployments/` (new)
- `apps/web/src/app/`: `providers.tsx`, `router.tsx`, `config.ts`
- `apps/web/src/api/schema.d.ts`, `package.json`, `package-lock.json`
- `apps/web/tests/`: sign-in and create-deployment tests
- `.project-knm/modules.lock.json`, `.project-knm/stack.json` (auth module change)

No database schema change: `companies` and `deployments` already exist in `apps/api/migrations/0001_db_design.sql`.

## Configuration
- API: `FIREBASE_PROJECT_ID`.
- Web: `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_APP_ID`; `API_PROXY_TARGET` for local development.
- The Firebase project needs the email/password sign-in method enabled and at least one admin user.

## Tests
- Token verification with a locally generated RSA key: valid; expired; wrong audience or issuer; HS256 or `none`; missing configuration.
- Create deployment: 201 with defaults; embed keys differ across deployments; blank or missing fields and client-supplied `embed_key` give 422 with nothing stored; anonymous gives 401.
- Company: created on first deployment, reused on the second; two users get two companies.
- Web: sign-in gate, form validation, success view with embed key.

## Risks
- Replacing a scaffolded module affects its contract and fit tests and the injection record.
- Verification needs network access to Google's keys; tests must inject the key source and never call out.
- Any Firebase user of the project becomes a company on first use. If self sign-up is enabled in Firebase, anyone can create deployments.
- Vite's `import.meta.env` does not work under the current Jest setup without care; read it in one module that tests replace.

## Assumptions
- One Firebase user per company; shared company accounts and roles are not in scope.
- Admins sign in with email and password; account creation happens in the Firebase console, so there is no sign-up screen.
- The defaults cannot be set at creation time in this work item.
- Listing, editing and deleting deployments, document upload, the chat widget, and enforcing history or rate limits are out of scope.
- A company may create more than one deployment.
