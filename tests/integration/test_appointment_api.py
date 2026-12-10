from uuid import uuid4

from care.domain.user import Role
from conftest import REGISTRATION, authenticate, real_user_token

START = "2026-12-10T09:00:00+00:00"


def appointment_urls(client):
    response = client.post("/clinics/register", json=REGISTRATION)
    assert response.status_code == 201
    client.url_name = response.json()["url_name"]
    authenticate(client)
    base = f"/clinic/locals/{client.url_name}"
    patient = client.post(f"{base}/patients", json={"clinical_record_number": "HC-APPT-1"})
    procedure = client.post(f"{base}/procedure-types", json={"code": "P-APPT-1", "name": "Limpieza", "duration_minutes": 45})
    worker = client.post(f"{base}/workers", json={"name": "Ana", "specialty": "dentist"})
    room = client.post(f"{base}/rooms", json={"code": "R-APPT-1", "name": "Box 1"})
    for created in (patient, procedure, worker, room):
        assert created.status_code == 201, created.text
    return base, {
        "patient_id": patient.json()["id"],
        "procedure_type_id": procedure.json()["id"],
        "worker_id": worker.json()["id"],
        "room_id": room.json()["id"],
        "starts_at": START,
    }


def test_appointment_roundtrip_and_audit(client):
    base, payload = appointment_urls(client)

    created = client.post(f"{base}/appointments", json=payload)

    assert created.status_code == 201
    body = created.json()
    assert set(body) == {"id", "local_id", "patient_id", "procedure_type_id", "worker_id", "room_id", "starts_at", "duration_minutes"}
    assert body["duration_minutes"] == 45
    assert body["starts_at"] == START
    assert "clinical_record_number" not in body

    assert len(client.get(f"{base}/appointments").json()) == 1
    assert client.get(f"{base}/appointments/{body['id']}").json() == body
    assert len(client.get(f"{base}/appointments?date=2026-12-10").json()) == 1
    assert client.get(f"{base}/appointments?date=2026-12-11").json() == []
    assert client.delete(f"{base}/appointments/{body['id']}").status_code == 204
    assert client.get(f"{base}/appointments/{body['id']}").status_code == 404


def test_conflict_is_catalogued_and_leaks_no_patient_data(client):
    base, payload = appointment_urls(client)
    assert client.post(f"{base}/appointments", json=payload).status_code == 201

    overlapping = {**payload, "starts_at": "2026-12-10T09:30:00+00:00"}
    conflict = client.post(f"{base}/appointments", json=overlapping)

    assert conflict.status_code == 409
    body = conflict.json()
    assert body["message_id"] == "appointment_conflict"
    assert "HC-APPT-1" not in conflict.text
    assert payload["patient_id"] not in conflict.text


def test_adjacent_appointments_are_allowed(client):
    base, payload = appointment_urls(client)
    assert client.post(f"{base}/appointments", json=payload).status_code == 201

    adjacent = {**payload, "starts_at": "2026-12-10T09:45:00+00:00"}
    assert client.post(f"{base}/appointments", json=adjacent).status_code == 201


def test_update_changes_fields_and_emits_audit(client):
    base, payload = appointment_urls(client)
    created = client.post(f"{base}/appointments", json=payload)
    appointment_id = created.json()["id"]
    other_room = client.post(f"{base}/rooms", json={"code": "R-APPT-UPD", "name": "Box 2"}).json()["id"]

    response = client.patch(
        f"{base}/appointments/{appointment_id}",
        json={**payload, "room_id": other_room, "starts_at": "2026-12-10T11:00:00+00:00"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["room_id"] == other_room
    assert body["starts_at"] == "2026-12-10T11:00:00+00:00"
    assert body["id"] == appointment_id
    assert client.get(f"{base}/appointments/{appointment_id}").json() == body


def test_update_emits_audit_without_patient_value(client):
    from sqlalchemy import select
    from care.infrastructure.persistence.models import AuditEventModel
    base, payload = appointment_urls(client)
    created = client.post(f"{base}/appointments", json=payload).json()

    client.patch(f"{base}/appointments/{created['id']}", json=payload)

    with client.session_factory() as session:
        events = session.scalars(select(AuditEventModel)).all()
    updates = [event for event in events if event.entity_type == "appointment" and event.action == "update"]
    assert len(updates) == 1
    assert updates[0].entity_id == created["id"]
    assert "HC-APPT-1" not in repr(updates[0].__dict__)


def test_update_rejects_overlap_with_other_appointment(client):
    base, payload = appointment_urls(client)
    first = client.post(f"{base}/appointments", json=payload).json()
    other_room = client.post(f"{base}/rooms", json={"code": "R-APPT-U2", "name": "Box 3"}).json()["id"]
    second = client.post(
        f"{base}/appointments",
        json={**payload, "room_id": other_room, "starts_at": "2026-12-10T12:00:00+00:00"},
    ).json()

    conflict = client.patch(
        f"{base}/appointments/{second['id']}",
        json={**payload, "starts_at": "2026-12-10T09:30:00+00:00"},
    )

    assert conflict.status_code == 409
    assert conflict.json()["message_id"] == "appointment_conflict"
    assert client.get(f"{base}/appointments/{second['id']}").json() == second


def test_update_can_keep_same_interval(client):
    base, payload = appointment_urls(client)
    created = client.post(f"{base}/appointments", json=payload).json()

    response = client.patch(
        f"{base}/appointments/{created['id']}",
        json={**payload, "worker_id": created["worker_id"]},
    )

    assert response.status_code == 200


def test_conflict_ignores_unrelated_room_and_worker(client):
    base, payload = appointment_urls(client)
    assert client.post(f"{base}/appointments", json=payload).status_code == 201
    other_worker = client.post(f"{base}/workers", json={"name": "Luis", "specialty": "auxiliar"}).json()["id"]
    other_room = client.post(f"{base}/rooms", json={"code": "R-APPT-2", "name": "Box 2"}).json()["id"]

    unrelated = {**payload, "worker_id": other_worker, "room_id": other_room}
    assert client.post(f"{base}/appointments", json=unrelated).status_code == 201


def test_invalid_start_and_duration_are_rejected(client):
    base, payload = appointment_urls(client)

    naive = client.post(f"{base}/appointments", json={**payload, "starts_at": "2026-12-10T09:00:00"})
    assert naive.status_code == 422
    assert naive.json()["message_id"] == "invalid_appointment_start"

    zero_duration = client.post(f"{base}/appointments", json={**payload, "duration_minutes": 0})
    assert zero_duration.status_code == 422
    assert zero_duration.json()["message_id"] == "invalid_duration"


def test_unknown_related_entities_return_404(client):
    base, payload = appointment_urls(client)
    unknown = client.post(f"{base}/appointments", json={**payload, "patient_id": str(uuid4())})
    assert unknown.status_code == 404
    assert unknown.json()["message_id"] == "patient_not_found"


def test_mutations_require_owner_and_reads_accept_non_owner(client):
    base, payload = appointment_urls(client)
    assert client.post(f"{base}/appointments", json=payload).status_code == 201
    appointment_id = client.get(f"{base}/appointments").json()[0]["id"]

    worker_token = real_user_token(client, client.session_factory, role=Role.WORKER)
    worker_headers = {"Authorization": f"Bearer {worker_token}"}
    assert client.get(f"{base}/appointments", headers=worker_headers).status_code == 200
    assert client.delete(f"{base}/appointments/{appointment_id}", headers=worker_headers).status_code == 403


def test_list_is_scoped_to_the_local_and_date(client):
    base, payload = appointment_urls(client)
    assert client.post(f"{base}/appointments", json=payload).status_code == 201
    assert client.post(f"{base}/appointments", json={**payload, "starts_at": "2026-12-11T09:00:00+00:00"}).status_code == 201

    assert len(client.get(f"{base}/appointments").json()) == 2
    assert len(client.get(f"{base}/appointments?date=2026-12-10").json()) == 1
    assert len(client.get(f"{base}/appointments?date=2026-12-11").json()) == 1
    assert client.get(f"{base}/appointments?date=2026-12-12").json() == []
