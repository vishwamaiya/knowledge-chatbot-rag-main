"""CORS for the public chat routes: the widget runs on company sites, so any origin may call them, without credentials.

Every other route keeps the CORS_ORIGINS setting.
"""

from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send


class ChatCORSMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.cors = CORSMiddleware(app, allow_origins=["*"], allow_methods=["POST"], allow_headers=["content-type"])

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        public = path == "/chat/sessions" or path.startswith("/chat/sessions/")
        await (self.cors if public else self.app)(scope, receive, send)
