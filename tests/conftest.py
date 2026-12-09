import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("CARE_JWT_SECRET", "test-only-signing-key-with-at-least-32-bytes")

from care.infrastructure.auth.jwt import PyJwtTokenService
from care.infrastructure.http.app import build_app
from care.infrastructure.http.origins import DEVELOPMENT_ORIGIN
from care.infrastructure.persistence.database import build_session_factory
from care.infrastructure.persistence.models import Base

TEST_SECRET = os.environ["CARE_JWT_SECRET"]
PASSWORD = "ValidPass12!"
EMAIL = "ana@example.com"
REGISTRATION = {
    "clinic": {"name": "Sonrisas", "brand_color": "#0F8B8D"},
    "local": {"name": "Centro", "telephone": "+34910000000"},
    "owner": {"name": "Ana", "surname": "García", "email": EMAIL, "password": PASSWORD},
}


def memory_session_factory() -> sessionmaker[Session]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return build_session_factory(engine)


def tokens() -> PyJwtTokenService:
    return PyJwtTokenService(TEST_SECRET)


@pytest.fixture
def session_factory() -> sessionmaker[Session]:
    return memory_session_factory()


@pytest.fixture
def client(session_factory):
    with TestClient(build_app(session_factory, DEVELOPMENT_ORIGIN, tokens())) as client:
        yield client


def login_token(client, email=EMAIL, password=PASSWORD) -> str:
    response = client.post("/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def authenticate(client, email=EMAIL, password=PASSWORD):
    client.headers.update({"Authorization": f"Bearer {login_token(client, email, password)}"})
    return client


@pytest.fixture
def auth_client(client):
    response = client.post("/clinics/register", json=REGISTRATION)
    assert response.status_code == 201
    client.clinic_id = response.json()["clinic_id"]
    client.headers.update({"Authorization": f"Bearer {login_token(client)}"})
    yield client
