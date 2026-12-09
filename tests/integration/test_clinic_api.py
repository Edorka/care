from uuid import uuid4


def create_clinic(auth_client, name="Sonrisas", brand_color="#0F8B8D"):
    response = auth_client.get(f"/clinics/{auth_client.clinic_id}")
    assert response.status_code == 200
    return response.json()


def test_clinic_crud_flow(auth_client):
    clinic = create_clinic(auth_client)
    assert clinic["name"] == "Sonrisas"
    assert clinic["brand_color"] == "#0f8b8d"

    assert auth_client.get(f"/clinics/{clinic['id']}").json() == clinic
    assert [item["id"] for item in auth_client.get("/clinics").json()] == [clinic["id"]]

    updated = auth_client.patch(f"/clinics/{clinic['id']}", json={"brand_color": "#AABBCC"})
    assert updated.status_code == 200
    assert updated.json()["brand_color"] == "#aabbcc"

    assert auth_client.delete(f"/clinics/{clinic['id']}").status_code == 204
    assert auth_client.get(f"/clinics/{clinic['id']}").status_code == 404


def test_unknown_clinic_returns_translated_404(auth_client):
    response = auth_client.get(f"/clinics/{uuid4()}", headers={"Accept-Language": "es-ES,es;q=0.9"})
    assert response.status_code == 404
    body = response.json()
    assert body["message_id"] == "clinic_not_found"
    assert body["detail"] == "Clínica no encontrada"


def test_unsupported_locale_falls_back_to_english(auth_client):
    response = auth_client.get(f"/clinics/{uuid4()}", headers={"Accept-Language": "fr"})
    assert response.json()["detail"] == "Clinic not found"


def test_invalid_brand_color_returns_translated_422(auth_client):
    response = auth_client.post("/clinics", json={"name": "Sonrisas", "brand_color": "red"}, headers={"Accept-Language": "es"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_brand_color"


def test_malformed_request_returns_codes_without_authored_text(auth_client):
    response = auth_client.post("/clinics", json={"name": "Sonrisas"})
    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "type"}


def test_local_crud_flow_and_cascade(auth_client):
    clinic = create_clinic(auth_client)
    locals_url = f"/clinics/{clinic['id']}/locals"

    first = auth_client.post(locals_url, json={"name": "Centro", "telephone": "+34 91 000 00 00", "address": "Calle Mayor 1"})
    second = auth_client.post(locals_url, json={"name": "Norte", "telephone": "910000001"})
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["address"] == "Calle Mayor 1"
    assert second.json()["address"] is None
    assert len(auth_client.get(locals_url).json()) == 3

    local = first.json()
    repaired = auth_client.patch(f"{locals_url}/{local['id']}", json={"telephone": "+34 91 000 00 09", "address": "Calle Nueva 2"})
    assert repaired.status_code == 200
    assert repaired.json()["telephone"] == "+34 91 000 00 09"
    assert repaired.json()["address"] == "Calle Nueva 2"

    assert auth_client.delete(f"{locals_url}/{local['id']}").status_code == 204
    assert auth_client.get(f"{locals_url}/{local['id']}").status_code == 404

    assert auth_client.delete(f"/clinics/{clinic['id']}").status_code == 204
    assert auth_client.get(locals_url).status_code == 404


def test_local_endpoints_reject_another_clinic(auth_client):
    response = auth_client.post(f"/clinics/{uuid4()}/locals", json={"name": "Centro", "telephone": "910000000"})
    assert response.status_code == 403
    assert response.json()["message_id"] == "forbidden"


def test_invalid_telephone_returns_translated_422(auth_client):
    clinic = create_clinic(auth_client)
    response = auth_client.post(
        f"/clinics/{clinic['id']}/locals",
        json={"name": "Centro", "telephone": "12"},
        headers={"Accept-Language": "es"},
    )
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_telephone"
    assert "teléfono" in response.json()["detail"]


def test_blank_name_returns_translated_422(auth_client):
    response = auth_client.post("/clinics", json={"name": "   ", "brand_color": "#0f8b8d"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "empty_name"
