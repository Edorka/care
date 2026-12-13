from datetime import date
from uuid import uuid4

import pytest

from care.application import catalog_use_cases as use_cases
from care.application.ports import AuditEvent
from care.domain.clinic_catalog import Patient


class FakeAuditEvents:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def add(self, event: AuditEvent) -> None:
        self.events.append(event)

    def add_many(self, events: list[AuditEvent]) -> None:
        self.events.extend(events)


class FakePatients:
    def __init__(self) -> None:
        self.rows: dict = {}

    def add(self, patient: Patient) -> None:
        self.rows[patient.id] = patient

    def get(self, local_id, patient_id):
        return self.rows[patient_id]

    def list_for_local(self, local_id):
        return [patient for patient in self.rows.values() if patient.local_id == local_id]

    def save(self, patient: Patient) -> None:
        self.rows[patient.id] = patient

    def delete(self, local_id, patient_id) -> None:
        del self.rows[patient_id]


@pytest.fixture
def fakes():
    return FakePatients(), FakeAuditEvents()


def test_add_patient_emits_one_audit_event(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    patient = use_cases.add_patient(patients, events, actor_id, local_id, "HC-1")
    assert len(events.events) == 1
    event = events.events[0]
    assert event.actor_id == actor_id
    assert event.action == "create"
    assert event.entity_type == "patient"
    assert event.entity_id == patient.id


def test_list_patients_emits_one_read_event_per_patient(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    use_cases.add_patient(patients, events, actor_id, local_id, "HC-1")
    use_cases.add_patient(patients, events, actor_id, local_id, "HC-2")
    events.events.clear()
    found = use_cases.list_patients(patients, events, actor_id, local_id)
    assert len(found) == 2
    assert [event.action for event in events.events] == ["read", "read"]


def test_get_patient_emits_read_event(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    patient = use_cases.add_patient(patients, events, actor_id, local_id, "HC-1")
    events.events.clear()
    use_cases.get_patient(patients, events, actor_id, local_id, patient.id)
    assert events.events[0].action == "read"


def test_update_patient_emits_update_event(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    patient = use_cases.add_patient(patients, events, actor_id, local_id, "HC-1")
    events.events.clear()
    use_cases.update_patient(patients, events, actor_id, local_id, patient.id, "HC-2")
    assert events.events[0].action == "update"
    assert patients.get(local_id, patient.id).clinical_record_number == "HC-2"


def test_delete_patient_emits_delete_event(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    patient = use_cases.add_patient(patients, events, actor_id, local_id, "HC-1")
    events.events.clear()
    use_cases.delete_patient(patients, events, actor_id, local_id, patient.id)
    assert events.events[0].action == "delete"
    assert events.events[0].entity_id == patient.id


def test_audit_events_never_carry_patient_values(fakes):
    patients, events = fakes
    actor_id, local_id = uuid4(), uuid4()
    use_cases.add_patient(patients, events, actor_id, local_id, "HC-SECRET")
    for event in events.events:
        assert not hasattr(event, "clinical_record_number")
        assert "HC-SECRET" not in repr(event)


def test_no_audit_event_on_failed_read(fakes):
    patients, events = fakes
    with pytest.raises(KeyError):
        use_cases.get_patient(patients, events, uuid4(), uuid4(), uuid4())
    assert events.events == []
