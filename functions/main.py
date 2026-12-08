"""Cloud Functions entry: serves the FastAPI app of apps/api as the HTTPS function `api`.

functions/app is a copy of apps/api/app made at predeploy (scripts/copy-api.cjs). Edit apps/api, not the copy.
"""

import io
import json
import os
from functools import lru_cache

from a2wsgi import ASGIMiddleware
from firebase_functions import https_fn
from firebase_functions.options import set_global_options

set_global_options(region="asia-south1", max_instances=10)  # asia-south1: next to the Turso database (ap-south-1)

SECRETS = ["DATABASE_URL", "TURSO_AUTH_TOKEN", "OPENAI_API_KEY"]
API_PREFIX = "/api"


def _project_id() -> str:
    """The Firebase project this function runs in, from the variables the runtime sets."""
    return (
        os.environ.get("GCLOUD_PROJECT")
        or os.environ.get("GOOGLE_CLOUD_PROJECT")
        or json.loads(os.environ.get("FIREBASE_CONFIG") or "{}").get("projectId", "")
    )


@lru_cache
def _bridge() -> ASGIMiddleware:
    # Built on the first request: secrets exist only at runtime, and a2wsgi's event loop thread must start in the
    # serving process. All requests of an instance share that loop, which the async database pool needs.
    os.environ.setdefault("ENV", "production")  # keeps /docs and /openapi.json off
    # Sign-in tokens come from this project. Set here: Functions env files may not define FIREBASE_ variables.
    os.environ.setdefault("FIREBASE_PROJECT_ID", _project_id())
    if not os.environ.get("DATABASE_URL", "").startswith("libsql:"):
        raise RuntimeError("DATABASE_URL must be a libsql:// URL: Cloud Functions has no persistent disk for SQLite")

    from app.http.server import app

    return ASGIMiddleware(app)


@https_fn.on_request(secrets=SECRETS)
def api(req: https_fn.Request) -> https_fn.Response:
    environ = dict(req.environ)
    # Hosting forwards /api/...; the direct function URL has no prefix. The routes themselves have none.
    path = environ.get("PATH_INFO", "")
    if path == API_PREFIX or path.startswith(API_PREFIX + "/"):
        environ["PATH_INFO"] = path[len(API_PREFIX) :] or "/"
    body = req.get_data()
    environ["wsgi.input"] = io.BytesIO(body)
    environ["CONTENT_LENGTH"] = str(len(body))
    return https_fn.Response.from_app(_bridge(), environ, buffered=True)
