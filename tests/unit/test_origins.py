import pytest

from care.infrastructure.http.origins import (
    DEVELOPMENT_ORIGIN,
    allowed_origin_from_env,
)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    monkeypatch.delenv("CARE_ENV", raising=False)
    monkeypatch.delenv("CARE_FRONTEND_ORIGIN", raising=False)


def test_development_is_the_default(monkeypatch):
    assert allowed_origin_from_env() == DEVELOPMENT_ORIGIN


def test_development_ignores_frontend_origin(monkeypatch):
    monkeypatch.setenv("CARE_FRONTEND_ORIGIN", "https://care.ai.abscin.de")
    assert allowed_origin_from_env() == DEVELOPMENT_ORIGIN


def test_production_accepts_the_expected_domain(monkeypatch):
    monkeypatch.setenv("CARE_ENV", "production")
    monkeypatch.setenv("CARE_FRONTEND_ORIGIN", "https://care.ai.abscin.de")
    assert allowed_origin_from_env() == "https://care.ai.abscin.de"


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "https://localhost:1234",
        "http://127.0.0.1:1234",
        "http://care.ai.abscin.de",
        "*",
        "not-a-url",
    ],
)
def test_production_rejects_invalid_origins(monkeypatch, origin):
    monkeypatch.setenv("CARE_ENV", "production")
    monkeypatch.setenv("CARE_FRONTEND_ORIGIN", origin)
    with pytest.raises(RuntimeError):
        allowed_origin_from_env()


def test_production_requires_frontend_origin(monkeypatch):
    monkeypatch.setenv("CARE_ENV", "production")
    with pytest.raises(RuntimeError):
        allowed_origin_from_env()


@pytest.mark.parametrize("environment", ["staging", "", "PRODUCTION"])
def test_unknown_environment_is_rejected(monkeypatch, environment):
    monkeypatch.setenv("CARE_ENV", environment)
    with pytest.raises(RuntimeError):
        allowed_origin_from_env()
