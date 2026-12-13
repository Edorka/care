from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from care.application.appointment_use_cases import add_appointment
from care.application.ports import AuditEventRepository
from care.domain.appointment import Appointment, AppointmentConflict, AppointmentNotFound, InvalidAppointmentStart
from care.domain.clinic_catalog import InvalidDuration, ProcedureType


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


class MemoryAuditEvents:
    def __init__(self) -> None:
        self.events = []

    def add(self, event) -> None:
        self.events.append(event)

    def add_many(self, events) -> None:
        self.events.extend(events)


class MemoryAppointments:
    def __init__(self) -> None:
        self.items = {}

    def add(self, appointment) -> None:
        self.items[appointment.id] = appointment

    def get(self, local_id, appointment_id):
        item = self.items.get(appointment_id)
        if item is None or item.local_id != local_id:
            raise AppointmentNotFound(str(appointment_id))
        return item

    def list_for_local(self, local_id):
        return [item for item in self.items.values() if item.local_id == local_id]

    def list_for_date(self, local_id, day):
        return [item for item in self.list_for_local(local_id) if item.starts_at.date() == day]

    def delete(self, local_id, appointment_id) -> None:
        del self.items[appointment_id]


class MemoryEntityRepository:
    def __init__(self, entity) -> None:
        self.entity = entity

    def get(self, local_id, entity_id):
        return self.entity


def procedure(duration: int) -> ProcedureType:
    return ProcedureType(
        id=uuid4(), local_id=uuid4(), code="1.1.1.1.1", name="Exploración", duration_minutes=duration,
    )


def build_appointment(room_id, worker_id, start, duration=30) -> Appointment:
    return Appointment.register(
        uuid4(), uuid4(), uuid4(), worker_id, room_id, start, duration,
    )


def create(appointments, room_id, worker_id, start, duration=None, proc_duration=30):
    local_id = UUID("00000000-0000-0000-0000-000000000001")
    return add_appointment(
        appointments,
        MemoryEntityRepository(object()),
        MemoryEntityRepository(procedure(proc_duration)),
        MemoryEntityRepository(object()),
        MemoryEntityRepository(object()),
        MemoryAuditEvents(),
        uuid4(),
        local_id,
        uuid4(), uuid4(), worker_id, room_id,
        start,
        duration,
    )


def test_appointment_requires_timezone_aware_start():
    with pytest.raises(InvalidAppointmentStart):
        Appointment.register(uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), datetime(2026, 12, 10, 9), 30)


def test_appointment_rejects_non_positive_duration():
    with pytest.raises(InvalidDuration):
        Appointment.register(uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), at(10, 9), 0)


def test_ends_at_is_start_plus_duration():
    appointment = build_appointment(uuid4(), uuid4(), at(10, 9), 45)
    assert appointment.ends_at == at(10, 9, 45)


def test_adjacent_appointments_do_not_overlap():
    room, worker = uuid4(), uuid4()
    first = build_appointment(room, worker, at(10, 9), 30)
    second = build_appointment(room, worker, at(10, 9, 30), 30)
    assert not first.overlaps(second)
    assert not second.overlaps(first)


def test_contained_appointment_overlaps():
    room, worker = uuid4(), uuid4()
    first = build_appointment(room, worker, at(10, 9), 60)
    second = build_appointment(room, worker, at(10, 9, 15), 15)
    assert first.overlaps(second)


def test_same_start_overlaps():
    room, worker = uuid4(), uuid4()
    first = build_appointment(room, worker, at(10, 9))
    second = build_appointment(room, worker, at(10, 9))
    assert first.overlaps(second)


def test_different_room_same_worker_still_overlaps():
    worker = uuid4()
    first = build_appointment(uuid4(), worker, at(10, 9))
    second = build_appointment(uuid4(), worker, at(10, 9, 15))
    assert first.overlaps(second)


def test_different_worker_same_room_still_overlaps():
    room = uuid4()
    first = build_appointment(room, uuid4(), at(10, 9))
    second = build_appointment(room, uuid4(), at(10, 9, 15))
    assert first.overlaps(second)


def test_different_room_and_worker_do_not_overlap():
    first = build_appointment(uuid4(), uuid4(), at(10, 9))
    second = build_appointment(uuid4(), uuid4(), at(10, 9))
    assert not first.overlaps(second)


def test_use_case_rejects_conflicting_room_and_worker():
    appointments = MemoryAppointments()
    room, worker = uuid4(), uuid4()
    create(appointments, room, worker, at(10, 9), duration=60)
    with pytest.raises(AppointmentConflict):
        create(appointments, room, worker, at(10, 9, 30), duration=15)


def test_use_case_accepts_adjacent_appointments_with_heterogeneous_durations():
    appointments = MemoryAppointments()
    room, worker = uuid4(), uuid4()
    create(appointments, room, worker, at(10, 9), duration=45)
    create(appointments, room, worker, at(10, 9, 45), duration=90)
    assert len(appointments.items) == 2


def test_use_case_uses_procedure_duration_when_not_supplied():
    appointments = MemoryAppointments()
    created = create(appointments, uuid4(), uuid4(), at(10, 9), proc_duration=75)
    assert created.duration_minutes == 75


def test_use_case_normalizes_offset_to_utc():
    appointments = MemoryAppointments()
    start = datetime(2026, 12, 10, 11, 0, tzinfo=timezone(timedelta(hours=2)))
    created = create(appointments, uuid4(), uuid4(), start)
    assert created.starts_at == at(10, 9)
