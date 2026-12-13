import os

from uuid import uuid4

import pytest

os.environ.setdefault("CARE_JWT_SECRET", "test-only-signing-key-with-at-least-32-bytes")

from care.application.login_use_cases import login, refresh
from care.application.ports import Principal
from care.domain.user import InvalidCredentials, InvalidToken, Role, User, ensure_email
from care.infrastructure.auth.jwt import PyJwtTokenService, jwt_secret_from_env
from conftest import PASSWORD

SECRET = os.environ["CARE_JWT_SECRET"]


class FakeHasher:
    def hash(self, plain: str) -> str:
        return f"hashed:{plain}"

    def verify(self, plain: str, encoded: str) -> bool:
        return encoded == self.hash(plain)


class FakeUsers:
    def __init__(self, user=None) -> None:
        self.user = user
        self.looked_up = None

    def get_by_email(self, email: str):
        self.looked_up = email
        if self.user is None or self.user.email != email:
            return None
        return self.user


def make_user(active=True):
    user = User.register("Ana", "García", uuid4(), "ana@example.com", FakeHasher().hash(PASSWORD))
    if not active:
        user.deactivate()
    return user


def test_login_normalizes_email_before_lookup():
    users = FakeUsers(make_user())
    login(users, FakeHasher(), PyJwtTokenService(SECRET), "  ANA@Example.COM ", PASSWORD)
    assert users.looked_up == ensure_email("  ANA@Example.COM ")


@pytest.mark.parametrize("email,password,active", [
    ("missing@example.com", PASSWORD, True),
    ("ana@example.com", "WrongPass12!", True),
    ("not-an-email", PASSWORD, True),
    ("ana@example.com", PASSWORD, False),
])
def test_login_failures_are_indistinguishable(email, password, active):
    with pytest.raises(InvalidCredentials):
        login(FakeUsers(make_user(active)), FakeHasher(), PyJwtTokenService(SECRET), email, password)


class FakeDenylist:
    def __init__(self) -> None:
        self.used = set()

    def consume(self, jti: str, expires_at) -> bool:
        if jti in self.used:
            return False
        self.used.add(jti)
        return True


def test_refresh_rejects_access_token():
    tokens = PyJwtTokenService(SECRET)
    principal = Principal.from_user(make_user())
    with pytest.raises(InvalidToken):
        refresh(tokens, FakeDenylist(), tokens.issue(principal, "access"))


def test_refresh_issues_a_new_pair():
    tokens = PyJwtTokenService(SECRET)
    principal = Principal.from_user(make_user())
    pair = refresh(tokens, FakeDenylist(), tokens.issue(principal, "refresh"))
    assert pair.expires_in == 1800
    assert tokens.verify(pair.access_token, "access").user_id == principal.user_id


def test_refresh_rejects_replayed_token():
    tokens = PyJwtTokenService(SECRET)
    principal = Principal.from_user(make_user())
    denylist = FakeDenylist()
    token = tokens.issue(principal, "refresh")
    refresh(tokens, denylist, token)
    with pytest.raises(InvalidToken):
        refresh(tokens, denylist, token)


def test_verify_rejects_wrong_secret_and_wrong_type():
    tokens = PyJwtTokenService(SECRET)
    principal = Principal.from_user(make_user())
    token = tokens.issue(principal, "access")
    with pytest.raises(InvalidToken):
        PyJwtTokenService("another-signing-key-with-at-least-32-bytes").verify(token, "access")
    with pytest.raises(InvalidToken):
        tokens.verify(token, "refresh")


def test_verify_rejects_expired_token():
    from datetime import datetime, timedelta, timezone

    import jwt

    tokens = PyJwtTokenService(SECRET)
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": str(uuid4()), "clinic_id": str(uuid4()), "role": "owner", "typ": "access", "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        SECRET,
        algorithm="HS256",
    )
    with pytest.raises(InvalidToken):
        tokens.verify(expired, "access")


def test_token_contains_no_email():
    tokens = PyJwtTokenService(SECRET)
    token = tokens.issue(Principal.from_user(make_user()), "access")
    assert "ana@example.com" not in token
    assert "Ana" not in token


def test_principal_from_user_keeps_role_and_clinic():
    user = make_user()
    principal = Principal.from_user(user)
    assert principal.user_id == user.id
    assert principal.clinic_id == user.clinic_id
    assert principal.role == Role.OWNER


def test_jwt_secret_from_env_requires_a_value(monkeypatch):
    monkeypatch.delenv("CARE_JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        jwt_secret_from_env()
    monkeypatch.setenv("CARE_JWT_SECRET", "   ")
    with pytest.raises(RuntimeError):
        jwt_secret_from_env()
