from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from care.domain.clinic import Clinic, ClinicLocal
from care.domain.clinic_catalog import (
    BatchExists,
    ClinicalRecordNumberExists,
    Patient,
    PatientNotFound,
    ProcedureNotFound,
    ProcedureType,
    Resource,
    ResourceNotFound,
    Room,
    RoomCodeExists,
    RoomNotFound,
    Worker,
    WorkerNotFound,
)
from care.infrastructure.persistence.clinic_catalog_repository_sql import (
    SqlPatientRepository,
    SqlProcedureTypeRepository,
    SqlResourceRepository,
    SqlRoomRepository,
    SqlWorkerRepository,
)
from care.infrastructure.persistence.clinic_repository_sql import SqlClinicLocalRepository, SqlClinicRepository
from care.infrastructure.persistence.models import (
    ClinicLocalModel,
    PatientModel,
    ProcedureTypeModel,
    ResourceModel,
    RoomModel,
    WorkerModel,
)


@pytest.fixture
def two_locals(session_factory):
    with session_factory() as session:
        clinics = SqlClinicRepository(session)
        locals_ = SqlClinicLocalRepository(session)
        clinic = Clinic.register("Owner", "#000000")
        clinics.add(clinic)
        first = ClinicLocal.register(clinic.id, "Centro", "+34910000000")
        second = ClinicLocal.register(clinic.id, "Norte", "+34910000001")
        locals_.add(first)
        locals_.add(second)
        yield first.id, second.id


@pytest.fixture
def repos(session_factory):
    with session_factory() as session:
        yield {
            "patients": SqlPatientRepository(session),
            "rooms": SqlRoomRepository(session),
            "resources": SqlResourceRepository(session),
            "workers": SqlWorkerRepository(session),
            "procedures": SqlProcedureTypeRepository(session),
        }, session


def make_patient(local_id):
    return Patient.register(local_id, "HC-1")


def make_room(local_id):
    return Room.register(local_id, "R1", "Box 1")


def make_resource(local_id):
    return Resource.register(local_id, "03453120000011", "L1", "consumable", None, None, date(2026, 1, 1), 20, "pills")


def make_worker(local_id):
    return Worker.register(local_id, "Ana", "dentist")


def make_procedure(local_id):
    return ProcedureType.register(local_id, "P1", "Cleaning", 30)


ENTITIES = [
    ("patients", make_patient, PatientNotFound),
    ("rooms", make_room, RoomNotFound),
    ("resources", make_resource, ResourceNotFound),
    ("workers", make_worker, WorkerNotFound),
    ("procedures", make_procedure, ProcedureNotFound),
]


@pytest.mark.parametrize("name,factory,not_found", ENTITIES)
def test_entity_is_scoped_to_its_local(repos, two_locals, name, factory, not_found):
    repositories, _ = repos
    first, second = two_locals
    entity = factory(first)
    repositories[name].add(entity)
    assert [row.id for row in repositories[name].list_for_local(first)] == [entity.id]
    assert repositories[name].list_for_local(second) == []
    with pytest.raises(not_found):
        repositories[name].get(second, entity.id)


def test_patient_requires_clinical_record_number_uniqueness_per_local(repos, two_locals):
    repositories, _ = repos
    first, second = two_locals
    repositories["patients"].add(Patient.register(first, "HC-1"))
    with pytest.raises(ClinicalRecordNumberExists):
        repositories["patients"].add(Patient.register(first, "HC-1"))
    repositories["patients"].add(Patient.register(second, "HC-1"))


def test_room_code_is_unique_per_local(repos, two_locals):
    repositories, _ = repos
    first, second = two_locals
    repositories["rooms"].add(Room.register(first, "R1", "Box 1"))
    with pytest.raises(RoomCodeExists):
        repositories["rooms"].add(Room.register(first, "R1", "Box 2"))
    repositories["rooms"].add(Room.register(second, "R1", "Box 3"))


def test_batch_is_unique_per_local(repos, two_locals):
    repositories, _ = repos
    first, second = two_locals
    repositories["resources"].add(make_resource(first))
    with pytest.raises(BatchExists):
        repositories["resources"].add(make_resource(first))
    repositories["resources"].add(make_resource(second))


def test_deleting_local_cascades_to_all_catalogue_rows(session_factory, two_locals):
    first, _ = two_locals
    with session_factory() as session:
        SqlPatientRepository(session).add(make_patient(first))
        SqlRoomRepository(session).add(make_room(first))
        SqlResourceRepository(session).add(make_resource(first))
        SqlWorkerRepository(session).add(make_worker(first))
        SqlProcedureTypeRepository(session).add(make_procedure(first))
        session.delete(session.get(ClinicLocalModel, str(first)))
        session.commit()
    with session_factory() as session:
        for model in (PatientModel, RoomModel, ResourceModel, WorkerModel, ProcedureTypeModel):
            assert session.scalar(select(func.count()).select_from(model)) == 0
