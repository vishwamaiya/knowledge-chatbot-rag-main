# api

Python API (FastAPI). The virtual environment is not created for you.

```
python3 -m venv .venv && source .venv/bin/activate
pip install pip-tools
pip-compile requirements.in -o requirements.txt   # after requirements.in changes
pip install -r requirements.txt
```

Run, test and lint commands are added by the modules (python-build, pytest-testing, python-quality).

## Sign-in (Firebase Authentication)

Signed-in requests send a Firebase ID token as `Authorization: Bearer <token>`. Set `FIREBASE_PROJECT_ID` to the
project whose tokens are accepted (in Cloud Functions it is taken from the function's own project). Without it every
request with a token fails with 500. In the Firebase console enable the email/password sign-in method and add the admin
users. Every user of the project becomes a company on first use, so leave self sign-up disabled.

Checking tokens needs network access to Google's public keys.

## Deployments

`POST /deployments` (signed in), body `persona_name` and `persona_system_prompt`. Returns 201 with `id`, the persona,
a generated `embed_key`, `max_history_turns`, `rate_limit_per_minute` and `created_at`. Errors: 401 not signed in,
403 the company was deleted, 422 invalid input.

The tables come from `migrations/0001_db_design.sql`; for a local database `python -m scripts.db_push` creates missing ones.
