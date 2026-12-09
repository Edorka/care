from uuid import uuid4


def create_clinic(client, name="Sonrisas", brand_color="#0F8B8D"):
    response = client.post("/clinics", json={"name": name, "brand_color": brand_color})
    assert response.status_code == 201
    return response.json()


def test_clinic_crud_flow(client):
    clinic = create_clinic(client)
    assert clinic["name"] == "Sonrisas"
    assert clinic["brand_color"] == "#0f8b8d"

    assert client.get(f"/clinics/{clinic['id']}").json() == clinic
    assert [item["id"] for item in client.get("/clinics").json()] == [clinic["id"]]

    updated = client.patch(f"/clinics/{clinic['id']}", json={"brand_color": "#AABBCC"})
    assert updated.status_code == 200
    assert updated.json()["brand_color"] == "#aabbcc"

    assert client.delete(f"/clinics/{clinic['id']}").status_code == 204
    assert client.get(f"/clinics/{clinic['id']}").status_code == 404


def test_unknown_clinic_returns_translated_404(client):
    response = client.get(f"/clinics/{uuid4()}", headers={"Accept-Language": "es-ES,es;q=0.9"})
    assert response.status_code == 404
    body = response.json()
    assert body["message_id"] == "clinic_not_found"
    assert body["detail"] == "Clínica no encontrada"


def test_unsupported_locale_falls_back_to_english(client):
    response = client.get(f"/clinics/{uuid4()}", headers={"Accept-Language": "fr"})
    assert response.json()["detail"] == "Clinic not found"


def test_invalid_brand_color_returns_translated_422(client):
    response = client.post("/clinics", json={"name": "Sonrisas", "brand_color": "red"}, headers={"Accept-Language": "es"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_brand_color"


def test_malformed_request_returns_codes_without_authored_text(client):
    response = client.post("/clinics", json={"name": "Sonrisas"})
    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "type"}


def test_local_crud_flow_and_cascade(client):
    clinic = create_clinic(client)
    locals_url = f"/clinics/{clinic['id']}/locals"

    first = client.post(locals_url, json={"name": "Centro", "telephone": "+34 91 000 00 00"})
    second = client.post(locals_url, json={"name": "Norte", "telephone": "910000001"})
    assert first.status_code == 201 and second.status_code == 201
    assert len(client.get(locals_url).json()) == 2

    local = first.json()
    repaired = client.patch(f"{locals_url}/{local['id']}", json={"telephone": "+34 91 000 00 09"})
    assert repaired.status_code == 200
    assert repaired.json()["telephone"] == "+34 91 000 00 09"

    assert client.delete(f"{locals_url}/{local['id']}").status_code == 204
    assert client.get(f"{locals_url}/{local['id']}").status_code == 404

    assert client.delete(f"/clinics/{clinic['id']}").status_code == 204
    assert client.get(locals_url).status_code == 404


def test_local_endpoints_reject_unknown_clinic(client):
    response = client.post(f"/clinics/{uuid4()}/locals", json={"name": "Centro", "telephone": "910000000"})
    assert response.status_code == 404
    assert response.json()["message_id"] == "clinic_not_found"


def test_invalid_telephone_returns_translated_422(client):
    clinic = create_clinic(client)
    response = client.post(
        f"/clinics/{clinic['id']}/locals",
        json={"name": "Centro", "telephone": "12"},
        headers={"Accept-Language": "es"},
    )
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_telephone"
    assert "teléfono" in response.json()["detail"]


def test_blank_name_returns_translated_422(client):
    response = client.post("/clinics", json={"name": "   ", "brand_color": "#0f8b8d"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "empty_name"
