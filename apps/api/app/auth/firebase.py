"""Verification of Firebase Authentication ID tokens (RS256) with PyJWT.

The project id comes from FIREBASE_PROJECT_ID. Google's public keys are fetched on demand and cached.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import jwt
from pydantic_settings import BaseSettings, SettingsConfigDict

JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
ISSUER_PREFIX = "https://securetoken.google.com/"
ALGORITHM = "RS256"
CLOCK_SKEW_SECONDS = 30
MAX_UID_LENGTH = 128


class AuthConfigError(Exception):
    """FIREBASE_PROJECT_ID is missing: authentication fails closed."""


class AuthSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    firebase_project_id: str = ""  # FIREBASE_PROJECT_ID


@dataclass(frozen=True)
class AuthClaims:
    user_id: str
    tenant_id: str | None = None
    roles: list[str] = field(default_factory=list)
    claims: dict[str, Any] = field(default_factory=dict)


@lru_cache
def _jwks_client() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(JWKS_URL, cache_keys=True, lifespan=3600, timeout=10)


def signing_key(token: str) -> Any:
    """Google's public key for the token's key id. Tests replace this function so nothing goes over the network."""
    return _jwks_client().get_signing_key_from_jwt(token).key


def verify_token(token: str, settings: AuthSettings | None = None) -> AuthClaims:
    """Only RS256 is accepted; exp, iat, sub, aud and iss are required and aud and iss must name this project.
    Raises AuthConfigError for a missing configuration and jwt.PyJWTError for a bad token."""
    project = (settings or AuthSettings()).firebase_project_id.strip()
    if not project:
        raise AuthConfigError("FIREBASE_PROJECT_ID must be set")
    if jwt.get_unverified_header(token).get("alg") != ALGORITHM:  # refused before any key is fetched
        raise jwt.InvalidAlgorithmError("unsupported algorithm")
    payload = jwt.decode(
        token,
        signing_key(token),
        algorithms=[ALGORITHM],
        audience=project,
        issuer=ISSUER_PREFIX + project,
        leeway=CLOCK_SKEW_SECONDS,
        options={"require": ["exp", "iat", "sub", "aud", "iss"]},
    )
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject or len(subject) > MAX_UID_LENGTH:
        raise jwt.InvalidTokenError("token has no valid subject")
    tenant = payload.get("tenantId")
    roles = payload.get("roles")
    return AuthClaims(
        user_id=subject,
        tenant_id=tenant if isinstance(tenant, str) else None,
        roles=[r for r in roles if isinstance(r, str)] if isinstance(roles, list) else [],
        claims=payload,
    )
