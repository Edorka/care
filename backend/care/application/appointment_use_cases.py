from datetime import date, datetime
from uuid import UUID

from care.application.catalog_use_cases import emit_audit, emit_audit_many
from care.application.ports import AuditEventRepository
from care.domain.appointment import Appointment, AppointmentConflict
from care.domain.clinic_catalog import InsufficientUnits, InvalidUnits
from care.domain.clinic_catalog_repository import (
    AppointmentRepository,
    ConsumptionRepository,
    PatientRepository,
    ProcedureTypeRepository,
    ResourceRepository,
    RoomRepository,
    WorkerRepository,
)
from care.domain.consumption import Consumption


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


def _validate_allocations(
    resources: ResourceRepository,
    local_id: UUID,
    allocations: list[dict],
    held: dict[UUID, int] | None = None,
) -> None:
    needed: dict[UUID, int] = {}
    for allocation in allocations:
        resource_id = allocation["resource_id"]
        needed[resource_id] = needed.get(resource_id, 0) + allocation["units"]
    for resource_id, units in needed.items():
        if units <= 0:
            raise InvalidUnits()
        already_held = (held or {}).get(resource_id, 0)
        if resources.get(local_id, resource_id).units_left + already_held < units:
            raise InsufficientUnits()


def _held_units(consumptions: ConsumptionRepository, appointment_id: UUID) -> dict[UUID, int]:
    held: dict[UUID, int] = {}
    for consumption in consumptions.list_for_appointment(appointment_id):
        if consumption.status.value == "locked":
            held[consumption.resource_id] = held.get(consumption.resource_id, 0) + consumption.units
    return held


def _lock_allocations(
    resources: ResourceRepository,
    consumptions: ConsumptionRepository,
    local_id: UUID,
    appointment_id: UUID,
    allocations: list[dict],
) -> None:
    for allocation in allocations:
        resource_id = allocation["resource_id"]
        units = allocation["units"]
        if not resources.reserve(local_id, resource_id, units):
            raise InsufficientUnits()
        consumptions.add(Consumption.register(appointment_id, resource_id, units))


def _release_allocations(
    resources: ResourceRepository,
    consumptions: ConsumptionRepository,
    local_id: UUID,
    appointment_id: UUID,
) -> None:
    for consumption in consumptions.list_for_appointment(appointment_id):
        if consumption.status.value == "locked":
            resource = resources.get(local_id, consumption.resource_id)
            resource.release(consumption.units)
            resources.save(resource)
            consumptions.delete(consumption)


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
    resources: ResourceRepository | None = None,
    consumptions: ConsumptionRepository | None = None,
    allocations: list[dict] | None = None,
) -> Appointment:
    appointment = _build_appointment(
        appointments, patients, procedures, workers, rooms, local_id,
        patient_id, procedure_type_id, worker_id, room_id, starts_at, duration_minutes,
    )
    if resources and allocations is not None:
        _validate_allocations(resources, local_id, allocations)
    appointments.add(appointment)
    if resources and consumptions and allocations is not None:
        _lock_allocations(resources, consumptions, local_id, appointment.id, allocations)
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
    resources: ResourceRepository | None = None,
    consumptions: ConsumptionRepository | None = None,
    allocations: list[dict] | None = None,
) -> Appointment:
    current = appointments.get(local_id, appointment_id)
    updated = _build_appointment(
        appointments, patients, procedures, workers, rooms, local_id,
        patient_id, procedure_type_id, worker_id, room_id, starts_at, duration_minutes,
        exclude_id=appointment_id,
    )
    updated.id = current.id
    updated.local_id = current.local_id
    if resources and consumptions and allocations is not None:
        _validate_allocations(resources, local_id, allocations, _held_units(consumptions, appointment_id))
        _release_allocations(resources, consumptions, local_id, appointment_id)
        _lock_allocations(resources, consumptions, local_id, appointment_id, allocations)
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
    emit_audit_many(events, actor_id, "read", [appointment.id for appointment in found], "appointment")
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
    resources: ResourceRepository | None = None,
    consumptions: ConsumptionRepository | None = None,
) -> None:
    if resources and consumptions:
        _release_allocations(resources, consumptions, local_id, appointment_id)
    appointments.delete(local_id, appointment_id)
    emit_audit(events, actor_id, "delete", appointment_id, "appointment")
