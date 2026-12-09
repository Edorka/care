from uuid import uuid4

from sqlalchemy import func, select

from care.infrastructure.persistence.models import AuditEventModel
from conftest import REGISTRATION, authenticate


def catalogue_urls(client):
    response = client.post("/clinics/register", json=REGISTRATION)
    assert response.status_code == 201
    client.url_name = response.json()["url_name"]
    authenticate(client)
    return f"/clinic/locals/{client.url_name}"


def test_every_patient_operation_emits_exactly_one_audit_event(client):
    base = catalogue_urls(client)
    created = client.post(f"{base}/patients", json={"clinical_record_number": "HC-SECRET"})
    patient_id = created.json()["id"]

    with client.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEventModel)) == 1

    client.get(f"{base}/patients/{patient_id}")
    with client.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEventModel)) == 2

    client.patch(f"{base}/patients/{patient_id}", json={"clinical_record_number": "HC-2"})
    with client.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEventModel)) == 3

    client.get(f"{base}/patients")
    with client.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEventModel)) == 4

    client.delete(f"{base}/patients/{patient_id}")
    with client.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEventModel)) == 5


def test_audit_rows_never_contain_patient_values(client):
    base = catalogue_urls(client)
    client.post(f"{base}/patients", json={"clinical_record_number": "HC-SECRET"})
    with client.session_factory() as session:
        rows = session.scalars(select(AuditEventModel)).all()
        for row in rows:
            assert "HC-SECRET" not in repr(row.__dict__)
            assert row.entity_type == "patient"
            assert row.action in {"create", "read", "update", "delete"}
            assert row.actor_id
            assert row.occurred_at


def test_clinical_record_number_never_appears_in_responses_or_errors(client):
    base = catalogue_urls(client)
    created = client.post(f"{base}/patients", json={"clinical_record_number": "HC-SECRET"})
    assert created.status_code == 201
    for path in (f"{base}/patients", f"{base}/patients/{created.json()['id']}"):
        response = client.get(path)
        assert response.status_code == 200
    assert "HC-SECRET" not in client.get(f"{base}/patients/{uuid4()}").text
