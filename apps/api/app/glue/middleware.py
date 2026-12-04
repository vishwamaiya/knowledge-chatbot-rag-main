# Scaffold-owned glue file (KNM-085). Modules register at the markers below; do not edit the marked lines by hand.
# knm:imports
from app.auth.middleware import authenticate
from app.cache.middleware import cache_middleware  # knm:module memory-cache
from app.audit.middleware import audit_middleware  # knm:module audit-trail

middleware: list[dict[str, object]] = [
    # knm:entries
    {"id": "firebase-auth", "handler": authenticate},
    {"id": "audit-trail", "handler": audit_middleware},  # knm:module audit-trail
    {"id": "memory-cache", "handler": cache_middleware},  # knm:module memory-cache
    # knm:entries-end
]
