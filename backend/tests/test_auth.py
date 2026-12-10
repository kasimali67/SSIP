"""Auth adapter: mock in demo, Supabase JWT verification in full (no network)."""
from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core import security
from app.core.config import AppProfile, AuthMode, Settings
from app.core.security import get_current_user

SUPABASE_URL = "https://demo-project.supabase.co"
# Fake HS256 key for tests only; low entropy on purpose (not a real secret).
SECRET = "x" * 48


def make(**kwargs: object) -> Settings:
    return Settings(_env_file=None, **kwargs)  # type: ignore[call-arg]


def claims(**overrides: Any) -> dict[str, Any]:
    now = int(time.time())
    base = {
        "sub": "6f1c2b8e-3a51-4c8d-9f0e-0a1b2c3d4e5f",
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "iat": now,
        "exp": now + 600,
        "app_metadata": {"role": "citizen"},
    }
    base.update(overrides)
    return base


def bearer(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_demo_profile_uses_mock_user_without_a_token() -> None:
    user = get_current_user(None, make())
    assert user.is_mock and user.role == "citizen"


def test_full_profile_with_supabase_url_defaults_to_supabase_auth() -> None:
    s = make(app_profile=AppProfile.FULL, database_url="postgresql+asyncpg://u:p@h/db", supabase_url=SUPABASE_URL)
    assert s.effective_auth_mode is AuthMode.SUPABASE
    with pytest.raises(HTTPException) as info:
        get_current_user(None, s)
    assert info.value.status_code == 401


def supabase_settings() -> Settings:
    return make(auth_mode=AuthMode.SUPABASE, supabase_url=SUPABASE_URL, supabase_jwt_secret=SECRET)


def test_valid_hs256_token_is_accepted() -> None:
    token = jwt.encode(claims(), SECRET, algorithm="HS256")
    user = get_current_user(bearer(token), supabase_settings())
    assert user.id == claims()["sub"] and not user.is_mock


@pytest.mark.parametrize(
    "bad_claims",
    [
        {"exp": int(time.time()) - 10},  # expired
        {"aud": "anon"},  # wrong audience
        {"iss": "https://evil.example/auth/v1"},  # wrong issuer
    ],
)
def test_invalid_hs256_tokens_are_rejected(bad_claims: dict[str, Any]) -> None:
    token = jwt.encode(claims(**bad_claims), SECRET, algorithm="HS256")
    with pytest.raises(HTTPException) as info:
        get_current_user(bearer(token), supabase_settings())
    assert info.value.status_code == 401


def test_rs256_token_is_verified_with_the_jwks_key(monkeypatch: pytest.MonkeyPatch) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = jwt.encode(claims(), private_key, algorithm="RS256", headers={"kid": "k1"})

    class FakeJwks:
        def get_signing_key_from_jwt(self, _: str) -> Any:
            return SimpleNamespace(key=private_key.public_key())

    monkeypatch.setattr(security, "_jwks_client", lambda url: FakeJwks())
    user = get_current_user(bearer(token), make(auth_mode=AuthMode.SUPABASE, supabase_url=SUPABASE_URL))
    assert user.id == claims()["sub"]


def test_unsigned_token_is_rejected() -> None:
    token = jwt.encode(claims(), key="", algorithm="none")
    with pytest.raises(HTTPException):
        get_current_user(bearer(token), supabase_settings())
