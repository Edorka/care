import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from care.infrastructure.http.app import build_app
from care.infrastructure.http.origins import DEVELOPMENT_ORIGIN
from care.infrastructure.persistence.database import build_session_factory
from care.infrastructure.persistence.models import Base


def memory_session_factory() -> sessionmaker[Session]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return build_session_factory(engine)


@pytest.fixture
def session_factory() -> sessionmaker[Session]:
    return memory_session_factory()


@pytest.fixture
def client(session_factory):
    with TestClient(build_app(session_factory, DEVELOPMENT_ORIGIN)) as client:
        yield client
