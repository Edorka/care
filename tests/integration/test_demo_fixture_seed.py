import json
from datetime import date

from sqlalchemy import func, select

from care.domain.clinic_catalog import WorkerSpecialty
from care.infrastructure.persistence.models import (
    AppointmentModel,
    ClinicLocalModel,
    ClinicModel,
    PatientModel,
    ProcedureTypeModel,
    ResourceModel,
    RoomCapabilityModel,
    RoomModel,
    UserModel,
    WorkerModel,
)
from care.infrastructure.seed.demo_fixture import seed
from tests.conftest import memory_session_factory

TODAY = date(2026, 12, 14)
DEMO_EMAIL = "demo@care.example"


def counts(session_factory):
    with session_factory() as session:
        return {
            "clinics": session.scalar(select(func.count()).select_from(ClinicModel)),
            "locals": session.scalar(select(func.count()).select_from(ClinicLocalModel)),
            "users": session.scalar(select(func.count()).select_from(UserModel)),
            "rooms": session.scalar(select(func.count()).select_from(RoomModel)),
            "patients": session.scalar(select(func.count()).select_from(PatientModel)),
            "workers": session.scalar(select(func.count()).select_from(WorkerModel)),
            "procedures": session.scalar(select(func.count()).select_from(ProcedureTypeModel)),
            "capabilities": session.scalar(select(func.count()).select_from(RoomCapabilityModel)),
            "resources": session.scalar(select(func.count()).select_from(ResourceModel)),
            "appointments": session.scalar(select(func.count()).select_from(AppointmentModel)),
        }


def test_fixture_creates_expected_rows(session_factory):
    seed(session_factory, today=TODAY)
    result = counts(session_factory)
    assert result == {
        "clinics": 1,
        "locals": 1,
        "users": 1,
        "rooms": 2,
        "patients": 10,
        "workers": 2,
        "procedures": 6,
        "capabilities": 12,
        "resources": 4,
        "appointments": 40,
    }


def test_fixture_is_idempotent(session_factory):
    seed(session_factory, today=TODAY)
    first = counts(session_factory)
    with session_factory() as session:
        ids = {
            "procedure_ids": session.scalars(select(ProcedureTypeModel.id)).all(),
            "patient_ids": session.scalars(select(PatientModel.id)).all(),
            "appointment_ids": session.scalars(select(AppointmentModel.id)).all(),
        }
    seed(session_factory, today=TODAY)
    assert counts(session_factory) == first
    with session_factory() as session:
        assert session.scalars(select(ProcedureTypeModel.id)).all() == ids["procedure_ids"]
        assert session.scalars(select(PatientModel.id)).all() == ids["patient_ids"]
        assert session.scalars(select(AppointmentModel.id)).all() == ids["appointment_ids"]


def test_hygienist_procedures_and_stock(session_factory):
    seed(session_factory, today=TODAY)
    with session_factory() as session:
        hygienist = session.scalar(
            select(WorkerModel).where(WorkerModel.specialty == WorkerSpecialty.AUXILIAR.value)
        )
        dentist = session.scalar(
            select(WorkerModel).where(WorkerModel.specialty == WorkerSpecialty.DENTIST.value)
        )
        assert hygienist is not None and dentist is not None
        procedures = session.scalars(select(ProcedureTypeModel)).all()
        hygienist_procedures = [
            procedure for procedure in procedures if "auxiliar" in procedure.required_specialties
        ]
        assert len(hygienist_procedures) >= 2
        categories = {
            category
            for procedure in procedures
            for category in json.loads(procedure.required_resource_categories)
        }
        stock_categories = {resource.category for resource in session.scalars(select(ResourceModel)).all()}
        assert categories <= stock_categories
        assert all(resource.units_left == resource.max_units for resource in session.scalars(select(ResourceModel)).all())


def test_fixture_does_not_hijack_another_clinics_centro(session_factory):
    with session_factory() as session:
        from care.domain.clinic import Clinic, ClinicLocal
        from care.infrastructure.persistence.models import clinic_to_model, local_to_model

        other = Clinic.register("Otra clínica", "#123456")
        other_local = ClinicLocal.register(other.id, "Centro", "+34000000001")
        session.add(clinic_to_model(other))
        session.add(local_to_model(other_local))
        session.commit()
        other_local_id = other_local.id
    seed(session_factory, today=TODAY)
    with session_factory() as session:
        demo = session.scalar(select(UserModel).where(UserModel.email == DEMO_EMAIL))
        assert demo is not None
        assert str(demo.clinic_id) != str(other.id)
        assert session.get(ClinicLocalModel, str(other_local_id)) is not None


def test_demo_password_is_hashed_and_output_is_clean(session_factory, capsys):
    seed(session_factory, today=TODAY)
    output = capsys.readouterr().out
    with session_factory() as session:
        owner = session.scalar(select(UserModel).where(UserModel.email == DEMO_EMAIL))
        assert owner is not None
        assert owner.password_hash.startswith("scrypt$")
        assert "Demo1234!abcd" not in owner.password_hash
    assert DEMO_EMAIL not in output
    assert "Demo1234!abcd" not in output
    assert "DEMO-001" not in output
