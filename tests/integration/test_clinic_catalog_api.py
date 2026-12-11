from uuid import uuid4

from care.domain.user import Role
from conftest import EMAIL, REGISTRATION, authenticate, real_user_token


def catalogue_urls(client):
    response = client.post("/clinics/register", json=REGISTRATION)
    assert response.status_code == 201
    body = response.json()
    client.url_name = body["url_name"]
    authenticate(client)
    return f"/clinic/locals/{client.url_name}"


def make_resource_payload(gtin="03453120000011", lot="L1", category="consumable", production=None, due="2027-01-01", max_units=20, unit="pills"):
    return {
        "gtin": gtin, "lot": lot, "category": category,
        "production_date": production, "due_date": due,
        "reception_date": "2026-01-01", "max_units": max_units, "unit": unit,
    }


def test_all_entities_roundtrip(client):
    base = catalogue_urls(client)
    room = client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 1"})
    assert room.status_code == 201 and room.json()["code"] == "R1" and room.json()["active"] is True

    resource = client.post(f"{base}/resources", json=make_resource_payload())
    assert resource.status_code == 201
    assert resource.json()["lot"] == "L1"
    assert resource.json()["due_date"] == "2027-01-01"
    assert resource.json()["max_units"] == 20 and resource.json()["units_left"] == 20
    assert resource.json()["unit"] == "pills"

    worker = client.post(f"{base}/workers", json={"name": "Ana", "specialty": "dentist"})
    assert worker.status_code == 201 and worker.json()["specialty"] == "dentist" and worker.json()["user_id"] is None

    procedure = client.post(f"{base}/procedure-types", json={
        "code": "P1", "name": "Cleaning", "duration_minutes": 30,
        "required_specialties": ["dentist", "auxiliar"],
        "required_resource_categories": ["consumable", "equipment"],
        "required_equipment": ["ultrasonic scaler"],
    })
    assert procedure.status_code == 201
    assert procedure.json()["required_specialties"] == ["dentist", "auxiliar"]

    patient = client.post(f"{base}/patients", json={"clinical_record_number": "HC-1"})
    assert patient.status_code == 201
    assert set(patient.json()) == {"id", "local_id", "clinical_record_number", "created_at"}

    assert len(client.get(f"{base}/rooms").json()) == 1
    assert len(client.get(f"{base}/resources").json()) == 1
    assert len(client.get(f"{base}/workers").json()) == 1
    assert len(client.get(f"{base}/procedure-types").json()) == 1
    assert len(client.get(f"{base}/patients").json()) == 1

    assert client.patch(f"{base}/rooms/{room.json()['id']}", json={"code": "R2", "name": "Box 2", "active": False}).json()["code"] == "R2"
    assert client.patch(f"{base}/workers/{worker.json()['id']}", json={"name": "Ana", "specialty": "orthodontist", "active": True}).json()["specialty"] == "orthodontist"
    assert client.patch(f"{base}/patients/{patient.json()['id']}", json={"clinical_record_number": "HC-2"}).json()["clinical_record_number"] == "HC-2"

    for collection, entity_id in [("rooms", room.json()["id"]), ("resources", resource.json()["id"]), ("workers", worker.json()["id"]), ("procedure-types", procedure.json()["id"]), ("patients", patient.json()["id"])]:
        assert client.delete(f"{base}/{collection}/{entity_id}").status_code == 204
        assert client.get(f"{base}/{collection}/{entity_id}").status_code == 404


def test_entities_are_invisible_across_locals(client):
    first = catalogue_urls(client)
    client.post(f"{first}/rooms", json={"code": "R1", "name": "Box 1"})
    second_local = client.post("/clinic/locals", json={"name": "Norte", "telephone": "910000001"}).json()["url_name"]
    second = f"/clinic/locals/{second_local}"
    assert client.get(f"{second}/rooms").json() == []
    assert client.get(f"{first}/rooms/{uuid4()}").status_code == 404


def test_unknown_local_is_rejected(client):
    catalogue_urls(client)
    response = client.get("/clinic/locals/no-existe/rooms")
    assert response.json()["message_id"] == "local_not_found"


def test_duplicate_keys_return_translated_conflicts(client):
    base = catalogue_urls(client)
    client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 1"})
    assert client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 2"}).json()["message_id"] == "room_code_exists"
    client.post(f"{base}/resources", json=make_resource_payload())
    assert client.post(f"{base}/resources", json=make_resource_payload()).json()["message_id"] == "batch_exists"
    client.post(f"{base}/patients", json={"clinical_record_number": "HC-1"})
    assert client.post(f"{base}/patients", json={"clinical_record_number": "HC-1"}).json()["message_id"] == "clinical_record_number_exists"
    client.post(f"{base}/procedure-types", json={"code": "P1", "name": "Cleaning", "duration_minutes": 30})
    assert client.post(f"{base}/procedure-types", json={"code": "P1", "name": "Other", "duration_minutes": 20}).json()["message_id"] == "procedure_code_exists"


def test_invalid_domain_values_return_translated_errors(client):
    base = catalogue_urls(client)
    assert client.post(f"{base}/resources", json=make_resource_payload(production="2026-02-01", due="2026-01-01")).json()["message_id"] == "invalid_resource_dates"
    assert client.post(f"{base}/resources", json=make_resource_payload(category="unknown")).json()["message_id"] == "invalid_resource_category"
    assert client.post(f"{base}/workers", json={"name": "Ana", "specialty": "surgeon"}).json()["message_id"] == "invalid_specialty"
    assert client.post(f"{base}/procedure-types", json={"code": "P1", "name": "Cleaning", "duration_minutes": 0}).json()["message_id"] == "invalid_duration"
    assert client.post(f"{base}/patients", json={"clinical_record_number": "   "}).json()["message_id"] == "invalid_clinical_record_number"


def test_resource_without_due_date_and_empty_requirements(client):
    base = catalogue_urls(client)
    resource = client.post(f"{base}/resources", json=make_resource_payload(category="material", due=None))
    assert resource.json()["due_date"] is None
    procedure = client.post(f"{base}/procedure-types", json={"code": "P1", "name": "Cleaning", "duration_minutes": 15})
    assert procedure.json()["required_specialties"] == []
    assert procedure.json()["required_resource_categories"] == []
    assert procedure.json()["required_equipment"] == []


def test_worker_accepts_optional_user_id(client):
    base = catalogue_urls(client)
    user_id = str(uuid4())
    worker = client.post(f"{base}/workers", json={"name": "Ana", "specialty": "administrative", "user_id": user_id})
    assert worker.json()["user_id"] == user_id


def test_scan_endpoint_prefills_batch_fields(client):
    base = catalogue_urls(client)
    scanned = client.post(f"{base}/resources/scan", json={"raw": "]d201034531200000111719112510ABCD1234"})
    assert scanned.status_code == 200
    assert scanned.json()["gtin"] == "03453120000011"
    assert scanned.json()["due_date"] == "2019-11-25"
    assert scanned.json()["lot"] == "ABCD1234"
    assert client.post(f"{base}/resources/scan", json={"raw": "bad"}).json()["message_id"] == "invalid_gs1"


def test_mutations_require_owner_and_reads_accept_worker(client):
    base = catalogue_urls(client)
    worker_token = real_user_token(client, client.session_factory, role=Role.WORKER)
    worker = {"Authorization": f"Bearer {worker_token}"}
    assert client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 1"}, headers=worker).status_code == 403
    assert client.get(f"{base}/rooms", headers=worker).status_code == 200


def test_catalogue_is_invisible_across_clinics(client):
    base = catalogue_urls(client)
    client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 1"})
    other_email = "other@example.com"
    other = client.post("/clinics/register", json={
        **REGISTRATION,
        "clinic": {"name": "Otra", "brand_color": "#111111"},
        "owner": {**REGISTRATION["owner"], "email": other_email},
    })
    assert other.status_code == 201
    other_token = real_user_token(client, client.session_factory, email=other_email)
    other_headers = {"Authorization": f"Bearer {other_token}"}
    assert other.json()["url_name"] == "centro"
    assert client.get("/clinic/locals/centro/rooms", headers=other_headers).json() == []
    assert len(client.get("/clinic/locals/centro/rooms").json()) == 1


def test_rename_local_keeps_catalogue_rows(client):
    base = catalogue_urls(client)
    created = client.post(f"{base}/rooms", json={"code": "R1", "name": "Box 1"})
    renamed = client.patch(f"/clinic/locals/{client.url_name}", json={"name": "Nuevo Centro"})
    assert renamed.status_code == 200
    new_slug = renamed.json()["url_name"]
    assert client.get(f"/clinic/locals/{new_slug}/rooms").json()[0]["id"] == created.json()["id"]
    assert client.get(f"/clinic/locals/{client.url_name}/rooms").status_code == 404


def test_deactivated_user_token_is_rejected(client):
    base = catalogue_urls(client)
    token = client.headers["Authorization"]
    with client.session_factory() as session:
        from datetime import datetime, timezone

        from sqlalchemy import select

        from care.infrastructure.persistence.models import UserModel, timestamp_to_string

        model = session.scalar(select(UserModel).where(UserModel.email == EMAIL))
        model.deactivated_at = timestamp_to_string(datetime.now(timezone.utc))
        session.commit()
    client.headers.update({"Authorization": token})
    response = client.get(f"{base}/patients")
    assert response.status_code == 401
    assert response.json()["message_id"] == "unauthorized"
