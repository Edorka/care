from datetime import date, datetime
from uuid import UUID

from care.application.catalog_use_cases import emit_audit
from care.application.ports import AuditEventRepository
from care.domain.appointment import Appointment, AppointmentConflict
from care.domain.clinic_catalog_repository import (
    AppointmentRepository,
    PatientRepository,
    ProcedureTypeRepository,
    RoomRepository,
    WorkerRepository,
)


def _build_appointment(
    appointments: AppointmentRepository,
    patients: PatientRepository,
    procedures: ProcedureTypeRepository,
    workers: WorkerRepository,
    rooms: RoomRepository,
    local_id: UUID,
    patient_id: UUID,
    procedure_type_id: UUID,
    worker_id: UUID,
    room_id: UUID,
    starts_at: datetime,
    duration_minutes: int | None,
    exclude_id: UUID | None = None,
) -> Appointment:
    patients.get(local_id, patient_id)
    procedure = procedures.get(local_id, procedure_type_id)
    workers.get(local_id, worker_id)
    rooms.get(local_id, room_id)
    appointment = Appointment.register(
        local_id, patient_id, procedure_type_id, worker_id, room_id, starts_at,
        procedure.duration_minutes if duration_minutes is None else duration_minutes,
    )
    existing = [item for item in appointments.list_for_local(local_id) if item.id != exclude_id]
    if any(appointment.overlaps(item) for item in existing):
        raise AppointmentConflict()
    return appointment


def add_appointment(
    appointments: AppointmentRepository,
    patients: PatientRepository,
    procedures: ProcedureTypeRepository,
    workers: WorkerRepository,
    rooms: RoomRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    patient_id: UUID,
    procedure_type_id: UUID,
    worker_id: UUID,
    room_id: UUID,
    starts_at: datetime,
    duration_minutes: int | None = None,
) -> Appointment:
    appointment = _build_appointment(
        appointments, patients, procedures, workers, rooms, local_id,
        patient_id, procedure_type_id, worker_id, room_id, starts_at, duration_minutes,
    )
    appointments.add(appointment)
    emit_audit(events, actor_id, "create", appointment.id, "appointment")
    return appointment


def update_appointment(
    appointments: AppointmentRepository,
    patients: PatientRepository,
    procedures: ProcedureTypeRepository,
    workers: WorkerRepository,
    rooms: RoomRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    appointment_id: UUID,
    patient_id: UUID,
    procedure_type_id: UUID,
    worker_id: UUID,
    room_id: UUID,
    starts_at: datetime,
    duration_minutes: int | None = None,
) -> Appointment:
    current = appointments.get(local_id, appointment_id)
    updated = _build_appointment(
        appointments, patients, procedures, workers, rooms, local_id,
        patient_id, procedure_type_id, worker_id, room_id, starts_at, duration_minutes,
        exclude_id=appointment_id,
    )
    updated.id = current.id
    updated.local_id = current.local_id
    appointments.save(updated)
    emit_audit(events, actor_id, "update", updated.id, "appointment")
    return updated


def list_appointments(
    appointments: AppointmentRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    day: date | None = None,
) -> list[Appointment]:
    found = appointments.list_for_date(local_id, day) if day else appointments.list_for_local(local_id)
    for appointment in found:
        emit_audit(events, actor_id, "read", appointment.id, "appointment")
    return found


def get_appointment(
    appointments: AppointmentRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    appointment_id: UUID,
) -> Appointment:
    appointment = appointments.get(local_id, appointment_id)
    emit_audit(events, actor_id, "read", appointment.id, "appointment")
    return appointment


def delete_appointment(
    appointments: AppointmentRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    appointment_id: UUID,
) -> None:
    appointments.delete(local_id, appointment_id)
    emit_audit(events, actor_id, "delete", appointment_id, "appointment")
