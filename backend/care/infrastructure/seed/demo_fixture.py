import argparse
import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import NamedTuple
from uuid import UUID

from care.application.ports import AuditEvent
from care.domain.clinic import Clinic, ClinicLocal
from care.domain.clinic_catalog import (
    Patient,
    ProcedureType,
    Resource,
    Room,
    RoomCapability,
    Worker,
)
from care.domain.appointment import Appointment
from care.domain.user import User
from care.infrastructure.persistence.clinic_catalog_repository_sql import (
    SqlAppointmentRepository,
    SqlAuditEventRepository,
    SqlPatientRepository,
    SqlProcedureTypeRepository,
    SqlResourceRepository,
    SqlRoomCapabilityRepository,
    SqlRoomRepository,
    SqlWorkerRepository,
)
from care.infrastructure.persistence.clinic_registration_repository_sql import SqlClinicRegistrationRepository
from care.infrastructure.persistence.clinic_repository_sql import SqlClinicLocalRepository
from care.infrastructure.persistence.database import build_engine, build_session_factory, database_url_from_env
from care.infrastructure.persistence.user_repository_sql import SqlUserLookup, ScryptPasswordHasher

FIXTURE_PATH = Path(__file__).with_name("demo_fixture.json")
LOCAL_URL_NAME = "centro"


class FixtureResult(NamedTuple):
    created: int
    skipped: int


def fixture() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def monday_of_current_week(today: date) -> date:
    return today - timedelta(days=today.weekday())


def appointment_slot(day: date, hour: str) -> datetime:
    parsed_time = time.fromisoformat(hour)
    return datetime.combine(day, parsed_time, tzinfo=timezone.utc)


def find_owned_local(locals_repo, clinic_id, url_name: str):
    return next(
        (item for item in locals_repo.list_for_clinic(clinic_id) if item.url_name == url_name),
        None,
    )


def seed(session_factory, today: date | None = None, data: dict | None = None) -> FixtureResult:
    data = fixture() if data is None else data
    today = date.today() if today is None else today
    monday = monday_of_current_week(today)
    created = 0
    skipped = 0
    with session_factory() as session:
        users = SqlUserLookup(session)
        locals_repo = SqlClinicLocalRepository(session)
        registration = SqlClinicRegistrationRepository(session)
        patients = SqlPatientRepository(session)
        rooms = SqlRoomRepository(session)
        capabilities = SqlRoomCapabilityRepository(session)
        procedures = SqlProcedureTypeRepository(session)
        resources = SqlResourceRepository(session)
        workers = SqlWorkerRepository(session)
        appointments = SqlAppointmentRepository(session)
        audit = SqlAuditEventRepository(session)

        owner_data = data["owner"]
        owner = users.get_by_email(owner_data["email"].strip().lower())
        local = None if owner is None else find_owned_local(locals_repo, owner.clinic_id, LOCAL_URL_NAME)
        if owner is None:
            clinic = Clinic.register(data["clinic"]["name"], data["clinic"]["brand_color"])
            local = ClinicLocal.register(
                clinic.id,
                data["clinic"]["local"]["name"],
                data["clinic"]["local"]["telephone"],
                data["clinic"]["local"]["address"],
            )
            local.change_url_name(LOCAL_URL_NAME)
            owner = User.register(
                owner_data["name"],
                owner_data["surname"],
                clinic.id,
                owner_data["email"],
                ScryptPasswordHasher().hash(owner_data["password"]),
            )
            registration.add(clinic, local, owner)
            created += 3
        else:
            if local is None:
                raise SystemExit("fixture_local_missing")
            skipped += 3
        actor_id = owner.id
        local_id = local.id

        known_patients = {item.clinical_record_number: item for item in patients.list_for_local(local_id)}
        patient_ids: dict[str, UUID] = {}
        for number in data["patients"]:
            known = known_patients.get(number)
            if known is None:
                entity = Patient.register(local_id, number)
                patients.add(entity)
                patient_ids[number] = entity.id
                created += 1
            else:
                patient_ids[number] = known.id
                skipped += 1

        known_rooms = {item.code: item for item in rooms.list_for_local(local_id)}
        room_ids: dict[str, UUID] = {}
        for room_data in data["rooms"]:
            known = known_rooms.get(room_data["code"])
            if known is None:
                entity = Room.register(local_id, room_data["code"], room_data["name"])
                rooms.add(entity)
                room_ids[room_data["code"]] = entity.id
                created += 1
            else:
                room_ids[room_data["code"]] = known.id
                skipped += 1

        known_workers = {item.name: item for item in workers.list_for_local(local_id)}
        worker_ids: dict[str, UUID] = {}
        for worker_data in data["workers"]:
            known = known_workers.get(worker_data["name"])
            if known is None:
                entity = Worker.register(local_id, worker_data["name"], worker_data["specialty"])
                workers.add(entity)
                worker_ids[worker_data["name"]] = entity.id
                created += 1
            else:
                worker_ids[worker_data["name"]] = known.id
                skipped += 1

        known_procedures = {item.code: item for item in procedures.list_for_local(local_id)}
        procedure_ids: dict[str, UUID] = {}
        for procedure_data in data["procedures"]:
            known = known_procedures.get(procedure_data["code"])
            if known is None:
                entity = ProcedureType.register(
                    local_id,
                    procedure_data["code"],
                    procedure_data["name"],
                    procedure_data["duration_minutes"],
                    procedure_data["required_specialties"],
                    procedure_data["required_resource_categories"],
                    procedure_data["required_equipment"],
                )
                procedures.add(entity)
                procedure_ids[procedure_data["code"]] = entity.id
                created += 1
            else:
                procedure_ids[procedure_data["code"]] = known.id
                skipped += 1

        for room_id in room_ids.values():
            known_capabilities = capabilities.list_for_room(local_id, room_id)
            if not known_capabilities:
                capabilities.replace_for_room(local_id, room_id, list(procedure_ids.values()))
                created += len(procedure_ids)
            else:
                skipped += len(known_capabilities)

        reception_date = monday
        known_batches = {(item.gtin, item.lot) for item in resources.list_for_local(local_id)}
        for resource_data in data["resources"]:
            key = (resource_data["gtin"], resource_data["lot"])
            if key not in known_batches:
                entity = Resource.register(
                    local_id,
                    resource_data["gtin"],
                    resource_data["lot"],
                    resource_data["category"],
                    reception_date + timedelta(days=resource_data["production_offset_days"]),
                    reception_date + timedelta(days=resource_data["due_offset_days"]),
                    reception_date,
                    resource_data["max_units"],
                    resource_data["unit"],
                )
                resources.add(entity)
                created += 1
            else:
                skipped += 1

        hygienist_name = next(
            worker["name"] for worker in data["workers"] if worker["specialty"] == "auxiliar"
        )
        dentist_name = next(
            worker["name"] for worker in data["workers"] if worker["specialty"] == "dentist"
        )
        hygienist_procedures = {
            entry["code"]
            for entry in data["procedures"]
            if "auxiliar" in entry["required_specialties"]
        }
        known_appointments = appointments.list_for_local(local_id)
        known_slots = {
            (item.room_id, item.starts_at.isoformat(), item.patient_id) for item in known_appointments
        }
        schedule = data["schedule"]
        for weekday in schedule["weekdays"]:
            day = monday + timedelta(days=weekday)
            for room_index, room_data in enumerate(data["rooms"]):
                room_code = room_data["code"]
                for slot_index, hour in enumerate(schedule["start_hours"]):
                    patient_number = data["patients"][(room_index * len(schedule["start_hours"]) + slot_index) % len(data["patients"])]
                    procedure_code = data["procedures"][(room_index + slot_index) % len(data["procedures"])]["code"]
                    worker_name = hygienist_name if procedure_code in hygienist_procedures else dentist_name
                    procedure = next(item for item in data["procedures"] if item["code"] == procedure_code)
                    starts_at = appointment_slot(day, hour)
                    patient_id = patient_ids[patient_number]
                    room_id = room_ids[room_code]
                    entity = Appointment.register(
                        local_id,
                        patient_id,
                        procedure_ids[procedure_code],
                        worker_ids[worker_name],
                        room_id,
                        starts_at,
                        procedure["duration_minutes"],
                    )
                    slot_key = (room_id, entity.starts_at.isoformat(), patient_id)
                    if slot_key in known_slots:
                        skipped += 1
                        continue
                    appointments.add(entity)
                    audit.add(
                        AuditEvent(
                            actor_id=actor_id,
                            action="fixture_appointment_created",
                            entity_type="appointment",
                            entity_id=entity.id,
                            occurred_at=datetime.now(timezone.utc),
                        )
                    )
                    created += 1

    return FixtureResult(created=created, skipped=skipped)


def main() -> None:
    argparse.ArgumentParser(description="Load the synthetic demo clinic fixture").parse_args()
    session_factory = build_session_factory(build_engine(database_url_from_env()))
    result = seed(session_factory)
    print(f"created={result.created} skipped={result.skipped}")


if __name__ == "__main__":
    main()
