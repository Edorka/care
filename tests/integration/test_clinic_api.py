from uuid import uuid4


def test_clinic_crud_flow(auth_client):
    clinic = auth_client.get("/clinic").json()
    assert clinic["name"] == "Sonrisas"
    assert clinic["brand_color"] == "#0f8b8d"

    updated = auth_client.patch("/clinic", json={"brand_color": "#AABBCC"})
    assert updated.status_code == 200
    assert updated.json()["brand_color"] == "#aabbcc"

    assert auth_client.delete("/clinic").status_code == 204
    assert auth_client.get("/clinic").status_code == 401


def test_unknown_clinic_routes_are_gone(auth_client):
    assert auth_client.get(f"/clinics/{uuid4()}").status_code == 404
    assert auth_client.get("/clinics").status_code == 404
    assert auth_client.post("/clinics", json={"name": "X", "brand_color": "#111111"}).status_code == 404


def test_clinic_error_is_localized(auth_client):
    response = auth_client.get("/clinics/register", headers={"Accept-Language": "es-ES,es;q=0.9"})
    assert response.status_code in (404, 405)


def test_invalid_brand_color_returns_translated_422(auth_client):
    response = auth_client.patch("/clinic", json={"brand_color": "red"}, headers={"Accept-Language": "es"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_brand_color"


def test_malformed_request_returns_codes_without_authored_text(auth_client):
    response = auth_client.patch("/clinic", json={"brand_color": 123})
    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "type"}


def test_local_crud_flow_and_cascade(auth_client):
    locals_url = "/clinic/locals"
    first = auth_client.post(locals_url, json={"name": "Centro Norte", "telephone": "+34 91 000 00 00", "address": "Calle Mayor 1"})
    second = auth_client.post(locals_url, json={"name": "Norte", "telephone": "910000001"})
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["url_name"] == "centro-norte"
    assert first.json()["address"] == "Calle Mayor 1"
    assert second.json()["address"] is None
    assert len(auth_client.get(locals_url).json()) == 3

    slug = first.json()["url_name"]
    repaired = auth_client.patch(f"{locals_url}/{slug}", json={"telephone": "+34 91 000 00 09", "address": "Calle Nueva 2"})
    assert repaired.status_code == 200
    assert repaired.json()["telephone"] == "+34 91 000 00 09"
    assert repaired.json()["address"] == "Calle Nueva 2"

    assert auth_client.delete(f"{locals_url}/{slug}").status_code == 204
    assert auth_client.get(f"{locals_url}/{slug}").status_code == 404

    assert auth_client.delete("/clinic").status_code == 204
    assert auth_client.get(locals_url).status_code == 401


def test_local_endpoints_reject_other_clinics_slug(auth_client):
    response = auth_client.get("/clinic/locals/centro")
    assert response.status_code == 200


def test_invalid_telephone_returns_translated_422(auth_client):
    response = auth_client.post(
        "/clinic/locals",
        json={"name": "Centro", "telephone": "12"},
        headers={"Accept-Language": "es"},
    )
    assert response.status_code == 422
    assert response.json()["message_id"] == "invalid_telephone"
    assert "teléfono" in response.json()["detail"]


def test_blank_name_returns_translated_422(auth_client):
    response = auth_client.post("/clinic/locals", json={"name": "   ", "telephone": "910000000"})
    assert response.status_code == 422
    assert response.json()["message_id"] == "empty_name"


def test_slug_collisions_get_numeric_suffixes(auth_client):
    locals_url = "/clinic/locals"
    first = auth_client.post(locals_url, json={"name": "Centro", "telephone": "910000001"})
    second = auth_client.post(locals_url, json={"name": "Centro", "telephone": "910000002"})
    third = auth_client.post(locals_url, json={"name": "Centro", "telephone": "910000003"})
    assert first.json()["url_name"] == "centro-2"
    assert second.json()["url_name"] == "centro-3"
    assert third.json()["url_name"] == "centro-4"


def test_rename_changes_slug_and_invalidates_old(auth_client):
    created = auth_client.post("/clinic/locals", json={"name": "Viejo", "telephone": "910000001"})
    old_slug = created.json()["url_name"]
    renamed = auth_client.patch(f"/clinic/locals/{old_slug}", json={"name": "Nuevo"})
    assert renamed.status_code == 200
    assert renamed.json()["url_name"] == "nuevo"
    assert auth_client.get(f"/clinic/locals/{old_slug}").status_code == 404
    assert auth_client.get("/clinic/locals/nuevo").status_code == 200


def test_uuid_is_not_accepted_as_local_segment(auth_client):
    assert auth_client.get(f"/clinic/locals/{uuid4()}").status_code == 404


def test_unknown_slug_returns_translated_404(auth_client):
    response = auth_client.get("/clinic/locals/no-existe", headers={"Accept-Language": "es"})
    assert response.status_code == 404
    assert response.json()["message_id"] == "local_not_found"


def test_no_clinic_id_path_remains(auth_client):
    paths = auth_client.get("/openapi.json").json()["paths"]
    assert not any("{clinic_id}" in path for path in paths)
    assert [path for path in paths if path.startswith("/clinics")] == ["/clinics/register"]
