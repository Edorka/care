from datetime import date, datetime, timezone
from uuid import UUID

from care.application.ports import AuditEvent, AuditEventRepository
from care.domain.clinic_catalog import (
    InvalidUnits,
    Patient,
    ProcedureType,
    Resource,
    Room,
    RoomCapability,
    Worker,
    ensure_code,
    ensure_dates,
    ensure_resource_category,
    ensure_unit,
)
from care.domain.clinic_catalog_repository import (
    ConsumptionRepository,
    PatientRepository,
    ProcedureTypeRepository,
    ResourceRepository,
    RoomCapabilityRepository,
    RoomRepository,
    WorkerRepository,
)
from care.domain.consumption import Consumption
from care.domain.gs1 import Gs1Fields, parse_gs1


def emit_audit(events: AuditEventRepository, actor_id: UUID, action: str, entity_id: UUID, entity_type: str = "patient") -> None:
    events.add(AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, occurred_at=datetime.now(timezone.utc)))


def emit_audit_many(events: AuditEventRepository, actor_id: UUID, action: str, entity_ids: list[UUID], entity_type: str = "patient") -> None:
    now = datetime.now(timezone.utc)
    events.add_many([
        AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, occurred_at=now)
        for entity_id in entity_ids
    ])


def add_patient(patients: PatientRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, clinical_record_number: str) -> Patient:
    patient = Patient.register(local_id, clinical_record_number)
    patients.add(patient)
    emit_audit(events, actor_id, "create", patient.id)
    return patient


def list_patients(patients: PatientRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID) -> list[Patient]:
    found = patients.list_for_local(local_id)
    emit_audit_many(events, actor_id, "read", [patient.id for patient in found])
    return found


def get_patient(patients: PatientRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, patient_id: UUID) -> Patient:
    patient = patients.get(local_id, patient_id)
    emit_audit(events, actor_id, "read", patient.id)
    return patient


def update_patient(patients: PatientRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, patient_id: UUID, clinical_record_number: str) -> Patient:
    patient = patients.get(local_id, patient_id)
    patient.change_clinical_record_number(clinical_record_number)
    patients.save(patient)
    emit_audit(events, actor_id, "update", patient.id)
    return patient


def delete_patient(patients: PatientRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, patient_id: UUID) -> None:
    patients.delete(local_id, patient_id)
    emit_audit(events, actor_id, "delete", patient_id)


def add_room(rooms: RoomRepository, local_id: UUID, code: str, name: str) -> Room:
    room = Room.register(local_id, code, name)
    rooms.add(room)
    return room


def list_rooms(rooms: RoomRepository, local_id: UUID) -> list[Room]:
    return rooms.list_for_local(local_id)


def get_room(rooms: RoomRepository, local_id: UUID, room_id: UUID) -> Room:
    return rooms.get(local_id, room_id)


def update_room(rooms: RoomRepository, local_id: UUID, room_id: UUID, code: str, name: str, active: bool) -> Room:
    room = rooms.get(local_id, room_id)
    room.code = ensure_code(code)
    room.rename(name)
    room.change_active(active)
    rooms.save(room)
    return room


def delete_room(rooms: RoomRepository, local_id: UUID, room_id: UUID) -> None:
    rooms.delete(local_id, room_id)


def list_room_capabilities(
    capabilities: RoomCapabilityRepository, rooms: RoomRepository, local_id: UUID, room_id: UUID
) -> list[RoomCapability]:
    rooms.get(local_id, room_id)
    return capabilities.list_for_room(local_id, room_id)


def replace_room_capabilities(
    capabilities: RoomCapabilityRepository,
    rooms: RoomRepository,
    procedures: ProcedureTypeRepository,
    local_id: UUID,
    room_id: UUID,
    procedure_type_ids: list[UUID],
) -> list[RoomCapability]:
    rooms.get(local_id, room_id)
    for procedure_type_id in procedure_type_ids:
        procedures.get(local_id, procedure_type_id)
    return capabilities.replace_for_room(local_id, room_id, procedure_type_ids)


def parse_scan(raw: str) -> Gs1Fields:
    return parse_gs1(raw)


def add_resource(
    resources: ResourceRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    gtin: str,
    lot: str,
    category: str,
    production_date: date | None,
    due_date: date | None,
    reception_date: date,
    max_units: int,
    unit: str,
) -> Resource:
    resource = Resource.register(local_id, gtin, lot, category, production_date, due_date, reception_date, max_units, unit)
    resources.add(resource)
    emit_audit(events, actor_id, "create", resource.id, "resource")
    return resource


def list_resources(resources: ResourceRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID) -> list[Resource]:
    found = resources.list_for_local(local_id)
    emit_audit_many(events, actor_id, "read", [resource.id for resource in found], "resource")
    return found


def get_resource(resources: ResourceRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, resource_id: UUID) -> Resource:
    resource = resources.get(local_id, resource_id)
    emit_audit(events, actor_id, "read", resource.id, "resource")
    return resource


def update_resource(
    resources: ResourceRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    resource_id: UUID,
    gtin: str,
    lot: str,
    category: str,
    production_date: date | None,
    due_date: date | None,
    reception_date: date,
    max_units: int,
    unit: str,
) -> Resource:
    if max_units <= 0:
        raise InvalidUnits()
    resource = resources.get(local_id, resource_id)
    resource.gtin = ensure_code(gtin)
    resource.lot = ensure_code(lot)
    resource.category = ensure_resource_category(category)
    resource.production_date = production_date
    resource.due_date = ensure_dates(production_date, due_date)
    resource.reception_date = reception_date
    resource.max_units = max_units
    resource.units_left = min(resource.units_left, max_units)
    resource.unit = ensure_unit(unit)
    resources.save(resource)
    emit_audit(events, actor_id, "update", resource.id, "resource")
    return resource


def delete_resource(resources: ResourceRepository, events: AuditEventRepository, actor_id: UUID, local_id: UUID, resource_id: UUID) -> None:
    resources.delete(local_id, resource_id)
    emit_audit(events, actor_id, "delete", resource_id, "resource")


def list_consumptions(consumptions: ConsumptionRepository, appointment_id: UUID) -> list[Consumption]:
    return consumptions.list_for_appointment(appointment_id)


def register_consumption(
    consumptions: ConsumptionRepository,
    resources: ResourceRepository,
    events: AuditEventRepository,
    actor_id: UUID,
    local_id: UUID,
    appointment_id: UUID,
    consumption_id: UUID,
    units: int,
) -> Consumption:
    consumption = consumptions.get(appointment_id, consumption_id)
    released = consumption.mark_used(units)
    resource = resources.get(local_id, consumption.resource_id)
    if released:
        resource.release(released)
        resources.save(resource)
    consumptions.save(consumption)
    emit_audit(events, actor_id, "update", consumption.id, "consumption")
    return consumption


def add_worker(workers: WorkerRepository, local_id: UUID, name: str, specialty: str, user_id: UUID | None = None) -> Worker:
    worker = Worker.register(local_id, name, specialty, user_id)
    workers.add(worker)
    return worker


def list_workers(workers: WorkerRepository, local_id: UUID) -> list[Worker]:
    return workers.list_for_local(local_id)


def get_worker(workers: WorkerRepository, local_id: UUID, worker_id: UUID) -> Worker:
    return workers.get(local_id, worker_id)


def update_worker(workers: WorkerRepository, local_id: UUID, worker_id: UUID, name: str, specialty: str, active: bool, user_id: UUID | None) -> Worker:
    worker = workers.get(local_id, worker_id)
    worker.rename(name)
    worker.change_specialty(specialty)
    worker.change_active(active)
    worker.link_user(user_id)
    workers.save(worker)
    return worker


def delete_worker(workers: WorkerRepository, local_id: UUID, worker_id: UUID) -> None:
    workers.delete(local_id, worker_id)


def add_procedure(procedures: ProcedureTypeRepository, local_id: UUID, code: str, name: str, duration_minutes: int, required_specialties: list[str], required_resource_categories: list[str], required_equipment: list[str]) -> ProcedureType:
    procedure = ProcedureType.register(local_id, code, name, duration_minutes, required_specialties, required_resource_categories, required_equipment)
    procedures.add(procedure)
    return procedure


def list_procedures(procedures: ProcedureTypeRepository, local_id: UUID) -> list[ProcedureType]:
    return procedures.list_for_local(local_id)


def get_procedure(procedures: ProcedureTypeRepository, local_id: UUID, procedure_id: UUID) -> ProcedureType:
    return procedures.get(local_id, procedure_id)


def update_procedure(procedures: ProcedureTypeRepository, local_id: UUID, procedure_id: UUID, code: str, name: str, duration_minutes: int, required_specialties: list[str], required_resource_categories: list[str], required_equipment: list[str]) -> ProcedureType:
    procedure = procedures.get(local_id, procedure_id)
    procedure.code = ensure_code(code)
    procedure.rename(name)
    procedure.change_duration(duration_minutes)
    procedure.change_requirements(required_specialties, required_resource_categories, required_equipment)
    procedures.save(procedure)
    return procedure


def delete_procedure(procedures: ProcedureTypeRepository, local_id: UUID, procedure_id: UUID) -> None:
    procedures.delete(local_id, procedure_id)
