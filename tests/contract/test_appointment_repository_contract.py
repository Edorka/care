from datetime import date, datetime, timezone
from uuid import uuid4

import pytest

from care.domain.appointment import Appointment, AppointmentNotFound
from care.infrastructure.persistence.clinic_catalog_repository_sql import SqlAppointmentRepository
from care.infrastructure.persistence.models import ClinicLocalModel, ClinicModel, PatientModel
from tests.unit.test_appointment_overlap import MemoryAppointments


def at(hour: int, minute: int = 0, day: int = 10) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


def build(local_id, patient_id, starts_at, duration=30) -> Appointment:
    return Appointment.register(local_id, patient_id, uuid4(), uuid4(), uuid4(), starts_at, duration)


def contract(repository, local_id, patient_id):
    first = build(local_id, patient_id, at(9), 45)
    second = build(local_id, patient_id, at(11), 90)
    other_day = build(local_id, patient_id, at(9, day=11))
    for appointment in (first, second, other_day):
        repository.add(appointment)

    assert repository.get(local_id, first.id) == first
    assert [item.id for item in repository.list_for_local(local_id)] == [first.id, second.id, other_day.id]
    assert [item.id for item in repository.list_for_date(local_id, date(2026, 12, 10))] == [first.id, second.id]
    assert repository.list_for_date(local_id, date(2026, 12, 12)) == []

    repository.delete(local_id, first.id)
    with pytest.raises(AppointmentNotFound):
        repository.get(local_id, first.id)
    assert len(repository.list_for_local(local_id)) == 2


def test_memory_adapter_satisfies_contract():
    contract(MemoryAppointments(), uuid4(), uuid4())


@pytest.fixture
def sql_repository(session_factory):
    local_id = uuid4()
    clinic_id = uuid4()
    patient_id = uuid4()
    with session_factory() as session:
        session.add(ClinicModel(id=str(clinic_id), name="Clínica", brand_color="#0F8B8D"))
        session.add(ClinicLocalModel(
            id=str(local_id), clinic_id=str(clinic_id), name="Centro",
            telephone="+34910000000", url_name="centro",
        ))
        session.flush()
        session.add(PatientModel(
            id=str(patient_id), local_id=str(local_id),
            clinical_record_number="HC-1", created_at="2026-12-10T09:00:00+00:00",
        ))
        session.commit()
    with session_factory() as session:
        yield SqlAppointmentRepository(session), local_id, patient_id


def test_sql_adapter_satisfies_contract(sql_repository):
    repository, local_id, patient_id = sql_repository
    contract(repository, local_id, patient_id)
