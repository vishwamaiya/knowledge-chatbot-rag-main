import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient

from app.auth import firebase
from app.auth.firebase import AuthClaims, AuthConfigError, AuthSettings, verify_token
from app.auth.middleware import authenticate, current_auth, require_auth, require_role
from app.http.app import create_app
from app.http.settings import Settings
from tests.firebase import PROJECT, bearer, claims, token, use_test_key

GLUE = Path(__file__).resolve().parents[2] / "app" / "glue"
ADMIN_ONLY = require_role("admin")


@pytest.fixture(autouse=True)
def firebase_project(monkeypatch):
    use_test_key(monkeypatch)


def make():
    app = FastAPI()
    authenticate(app)

    @app.get("/open")
    def open_route(request: Request):
        auth = current_auth(request)
        return {"user": auth.user_id if auth else None}

    @app.get("/private")
    def private(auth: AuthClaims = Depends(require_auth)):
        return {"user": auth.user_id}

    @app.get("/admin")
    def admin(auth: AuthClaims = Depends(ADMIN_ONLY)):
        return {"user": auth.user_id}

    return TestClient(app)


def test_a_valid_token_identifies_the_user():
    result = verify_token(token(email="a@example.com", roles=["admin", 7], tenantId="t1"))
    assert result.user_id == "uid-1"
    assert result.roles == ["admin"] and result.tenant_id == "t1"
    assert result.claims["email"] == "a@example.com"


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": int(time.time()) - 120},
        {"iat": int(time.time()) + 600},
        {"aud": "another-project"},
        {"iss": "https://securetoken.google.com/another-project"},
        {"exp": None},
        {"iat": None},
        {"sub": None},
        {"aud": None},
        {"iss": None},
        {"sub": ""},
        {"sub": "u" * 129},
    ],
)
def test_bad_claims_are_rejected(overrides):
    with pytest.raises(jwt.PyJWTError):
        verify_token(token(**overrides))


def test_a_token_signed_with_another_key_is_rejected():
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(jwt.PyJWTError):
        verify_token(token(key=other))


def test_only_rs256_is_accepted_and_no_key_is_fetched_for_others(monkeypatch):
    def fetched(_token):
        raise AssertionError("a key was fetched")

    monkeypatch.setattr(firebase, "signing_key", fetched)
    unsigned = jwt.encode(claims(), None, algorithm="none")
    for bad in (unsigned, token(key="s" * 40, algorithm="HS256"), token(algorithm="RS512"), "not-a-token"):
        with pytest.raises(jwt.PyJWTError):
            verify_token(bad)


def test_a_missing_project_id_fails_closed():
    with pytest.raises(AuthConfigError):
        verify_token(token(), AuthSettings(firebase_project_id="  "))


def test_the_signing_key_comes_from_googles_key_set(monkeypatch):
    monkeypatch.undo()  # the real signing_key, with the key set client replaced

    class Client:
        def get_signing_key_from_jwt(self, value):
            return type("Key", (), {"key": f"key-for-{value}"})()

    monkeypatch.setattr(firebase, "_jwks_client", Client)
    assert firebase.signing_key("abc") == "key-for-abc"
    assert firebase.JWKS_URL.startswith("https://www.googleapis.com/")


def test_no_header_or_another_scheme_is_anonymous():
    client = make()
    assert client.get("/open").json() == {"user": None}
    assert client.get("/open", headers={"Authorization": "Basic abc"}).json() == {"user": None}


def test_every_kind_of_bad_token_gets_the_same_401():
    client = make()
    bad = [
        bearer(aud="another-project"),
        {"Authorization": "Bearer not-a-token"},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer a b"},
    ]
    answers = {(r.status_code, r.text) for r in (client.get("/open", headers=h) for h in bad)}
    assert answers == {(401, '{"error":"unauthorized"}')}


def test_a_key_that_cannot_be_fetched_is_401(monkeypatch):
    def unreachable(_token):
        raise jwt.PyJWKClientError("unreachable")

    monkeypatch.setattr(firebase, "signing_key", unreachable)
    assert make().get("/open", headers=bearer()).status_code == 401


def test_guards_are_401_then_403_then_ok():
    client = make()
    assert client.get("/private").status_code == 401
    assert client.get("/private", headers=bearer()).json() == {"user": "uid-1"}
    assert client.get("/admin").status_code == 401
    assert client.get("/admin", headers=bearer()).status_code == 403
    assert client.get("/admin", headers=bearer(roles=["admin"])).json() == {"user": "uid-1"}


def test_missing_configuration_is_500_and_does_not_block_anonymous_calls(monkeypatch):
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "")
    client = make()
    r = client.get("/open", headers=bearer())
    assert r.status_code == 500 and r.json() == {"error": "auth-misconfigured"}
    assert client.get("/open").status_code == 200


def test_authentication_is_registered_outermost_in_the_middleware_glue():
    from app.glue.middleware import middleware

    assert middleware[0]["handler"] is authenticate
    assert "FIREBASE_PROJECT_ID" in (GLUE / "config.py").read_text()


def test_the_app_built_from_the_real_glue_authenticates():
    app = create_app(settings=Settings(env="production"))

    @app.get("/me")
    def me(auth: AuthClaims = Depends(require_auth)):
        return {"user": auth.user_id}

    client = TestClient(app)
    anonymous = client.get("/me")
    assert anonymous.status_code == 401 and anonymous.json() == {"error": "unauthorized"}
    assert client.get("/me", headers=bearer(aud=PROJECT)).json() == {"user": "uid-1"}
