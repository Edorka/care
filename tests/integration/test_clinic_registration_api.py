import pytest

from conftest import authenticate

PAYLOAD = {
    "clinic": {"name": "Sonrisas", "brand_color": "#0F8B8D"},
    "local": {"name": "Centro", "telephone": "+34910000000"},
    "owner": {
        "name": "  Ana  ",
        "surname": " García ",
        "email": "  ANA@Example.COM ",
        "password": "ValidPass12!",
    },
}


def register(client, **overrides):
    payload = {**PAYLOAD, **overrides}
    return client.post("/clinics/register", json=payload)


def test_registration_returns_all_ids_and_url_name(client):
    response = register(client)
    assert response.status_code == 201
    assert set(response.json()) == {"clinic_id", "local_id", "owner_id", "url_name"}
    assert response.json()["url_name"] == "centro"


def test_registration_url_name_folds_accents(client):
    response = register(client, local={"name": "Clínica Niños del Sur", "telephone": "+34910000000"})
    assert response.json()["url_name"] == "clinica-ninos-del-sur"


def test_registration_stores_optional_address(client):
    body = register(client, local={**PAYLOAD["local"], "address": "  Calle Mayor 1  "}).json()
    authenticate(client)
    local = client.get("/clinic/locals").json()[0]
    assert local["address"] == "Calle Mayor 1"


def test_registration_without_address_returns_null(client):
    register(client)
    authenticate(client)
    local = client.get("/clinic/locals").json()[0]
    assert local["address"] is None


def test_registration_response_never_exposes_secrets(client):
    body = register(client).json()
    assert "password" not in str(body)
    assert "password_hash" not in str(body)
    assert "email" not in str(body)


def test_registered_rows_are_visible_through_existing_endpoints(client):
    body = register(client).json()
    authenticate(client)
    assert client.get("/clinic").json()["name"] == "Sonrisas"
    assert client.get("/clinic/locals").json()[0]["name"] == "Centro"
    assert client.get(f"/clinic/locals/{body['url_name']}").json()["name"] == "Centro"


def test_duplicate_email_returns_translated_409_and_creates_no_rows(client):
    assert register(client).status_code == 201
    duplicate = register(client, clinic={"name": "Otra", "brand_color": "#111111"})
    assert duplicate.status_code == 409
    assert duplicate.json()["message_id"] == "email_already_exists"
    authenticate(client)
    assert len(client.get("/clinic/locals").json()) == 1


def test_duplicate_email_error_is_localized(client):
    register(client)
    duplicate = client.post("/clinics/register", json=PAYLOAD, headers={"Accept-Language": "es"})
    assert "Ya existe" in duplicate.json()["detail"]


@pytest.mark.parametrize(
    "owner_field,value,message_id",
    [
        ("email", "nope", "invalid_email"),
        ("password", "validpass12!", "invalid_password"),
        ("name", "   ", "empty_name"),
        ("surname", "", "empty_name"),
    ],
)
def test_invalid_owner_fields_return_translated_422(client, owner_field, value, message_id):
    owner = {**PAYLOAD["owner"], owner_field: value}
    response = register(client, owner=owner)
    assert response.status_code == 422
    assert response.json()["message_id"] == message_id


def test_removed_clinic_creation_route_is_gone(client):
    assert client.post("/clinics", json=PAYLOAD["clinic"]).status_code == 404
    assert register(client).status_code == 201
    authenticate(client)
    assert client.post("/clinics", json=PAYLOAD["clinic"]).status_code == 404
