import pytest

from care.domain.user import Role
from conftest import EMAIL, PASSWORD, REGISTRATION, TEST_SECRET, authenticate, login_token, real_user_token


def register_other(client):
    payload = {
        **REGISTRATION,
        "clinic": {"name": "Otra", "brand_color": "#111111"},
        "owner": {**REGISTRATION["owner"], "email": "other@example.com"},
    }
    response = client.post("/clinics/register", json=payload)
    assert response.status_code == 201
    return response.json()["clinic_id"]


def test_login_returns_a_token_pair(client):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    response = client.post("/login", json={"email": "  ANA@Example.COM ", "password": PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "refresh_token", "token_type", "expires_in"}
    assert body["token_type"] == "bearer"


def test_login_error_is_localized_and_generic(client):
    response = client.post("/login", json={"email": EMAIL, "password": "WrongPass12!"}, headers={"Accept-Language": "es"})
    assert response.status_code == 401
    assert response.json()["message_id"] == "invalid_credentials"
    assert "incorrectos" in response.json()["detail"]
    assert EMAIL not in str(response.json())


@pytest.mark.parametrize("email,password", [
    ("missing@example.com", PASSWORD),
    (EMAIL, "WrongPass12!"),
    ("nope", PASSWORD),
])
def test_login_failures_return_identical_bodies(client, email, password):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    first = client.post("/login", json={"email": email, "password": password})
    second = client.post("/login", json={"email": "missing@example.com", "password": PASSWORD})
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()


def test_protected_endpoints_require_a_token(client):
    assert client.get("/clinic").status_code == 401
    assert client.get("/clinic").json()["message_id"] == "unauthorized"


def test_malformed_or_invalid_token_is_rejected(client):
    for header in ["", "Basic abc", "Bearer nonsense"]:
        response = client.get("/clinic", headers={"Authorization": header})
        assert response.status_code == 401
        assert response.json()["message_id"] in {"unauthorized", "invalid_token"}


def test_three_public_routes_need_no_token(client):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    assert client.post("/login", json={"email": EMAIL, "password": PASSWORD}).status_code == 200
    assert client.post("/refresh", json={"refresh_token": "nonsense"}).status_code == 401


def test_refresh_returns_a_new_pair(client):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    tokens = client.post("/login", json={"email": EMAIL, "password": PASSWORD}).json()
    response = client.post("/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    assert response.json()["access_token"] != tokens["access_token"]


def test_refresh_rejects_access_token(client):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    token = login_token(client)
    response = client.post("/refresh", json={"refresh_token": token})
    assert response.status_code == 401
    assert response.json()["message_id"] == "invalid_token"


def test_refresh_token_cannot_be_replayed(client):
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    token = client.post("/login", json={"email": EMAIL, "password": PASSWORD}).json()["refresh_token"]
    assert client.post("/refresh", json={"refresh_token": token}).status_code == 200
    replay = client.post("/refresh", json={"refresh_token": token})
    assert replay.status_code == 401
    assert replay.json()["message_id"] == "invalid_token"


def test_owner_can_mutate_own_clinic(auth_client):
    response = auth_client.patch("/clinic", json={"brand_color": "#AABBCC"})
    assert response.status_code == 200


def test_owner_cannot_read_another_clinic(client):
    register_other(client)
    assert client.post("/clinics/register", json=REGISTRATION).status_code == 201
    authenticate(client)
    assert client.get("/clinic").json()["name"] == "Sonrisas"
    assert client.patch("/clinic", json={"name": "Changed"}).status_code == 200


def worker_token(client) -> str:
    return real_user_token(client, client.session_factory, role=Role.WORKER)


def test_non_owner_cannot_mutate(client):
    response = client.post(
        "/clinic/locals",
        json={"name": "X", "telephone": "910000000"},
        headers={"Authorization": f"Bearer {worker_token(client)}"},
    )
    assert response.status_code == 403


def test_reads_are_available_to_any_authenticated_user(client):
    response = client.get("/clinic", headers={"Authorization": f"Bearer {worker_token(client)}"})
    assert response.status_code == 200
