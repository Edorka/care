from datetime import date
from uuid import uuid4

import pytest

from care.domain.clinic_catalog import (
    InvalidClinicalRecordNumber,
    InvalidDuration,
    InvalidPackageInfo,
    InvalidResourceCategory,
    InvalidResourceDates,
    InvalidSpecialty,
    Patient,
    ProcedureType,
    Resource,
    ResourceCategory,
    Room,
    Worker,
    WorkerSpecialty,
)


def test_patient_registration_trims_record_number():
    patient = Patient.register(uuid4(), "  HC-1  ")
    assert patient.clinical_record_number == "HC-1"


def test_blank_clinical_record_number_is_rejected():
    with pytest.raises(InvalidClinicalRecordNumber):
        Patient.register(uuid4(), "   ")


def test_patient_has_only_pseudonymous_fields():
    patient = Patient.register(uuid4(), "HC-1")
    assert set(patient.__dataclass_fields__) == {"id", "local_id", "clinical_record_number", "created_at"}


def test_room_registration_defaults_to_active():
    room = Room.register(uuid4(), " R1 ", " Box 1 ")
    assert room.code == "R1" and room.name == "Box 1" and room.active is True


def test_resource_roundtrips_package_info():
    package = {"name": "Gauze", "lot": "L1", "supplier": "Acme", "contents": ["10 units"]}
    resource = Resource.register(uuid4(), "BC1", "consumable", package, date(2026, 1, 1))
    assert resource.package_info == package
    assert resource.category == ResourceCategory.CONSUMABLE
    assert resource.due_date is None


def test_resource_due_date_equal_to_reception_is_valid():
    resource = Resource.register(uuid4(), "BC1", "material", {}, date(2026, 1, 1), date(2026, 1, 1))
    assert resource.due_date == date(2026, 1, 1)


def test_due_date_before_reception_is_rejected():
    with pytest.raises(InvalidResourceDates):
        Resource.register(uuid4(), "BC1", "material", {}, date(2026, 2, 1), date(2026, 1, 1))


def test_change_due_date_revalidates():
    resource = Resource.register(uuid4(), "BC1", "material", {}, date(2026, 1, 1))
    with pytest.raises(InvalidResourceDates):
        resource.change_due_date(date(2025, 12, 31))


def test_non_object_package_info_is_rejected():
    with pytest.raises(InvalidPackageInfo):
        Resource.register(uuid4(), "BC1", "material", ["not", "an", "object"], date(2026, 1, 1))


def test_unknown_resource_category_is_rejected():
    with pytest.raises(InvalidResourceCategory):
        Resource.register(uuid4(), "BC1", "unknown", {}, date(2026, 1, 1))


def test_all_specialties_are_accepted():
    for specialty in WorkerSpecialty:
        assert Worker.register(uuid4(), "Ana", specialty.value).specialty == specialty


def test_unknown_specialty_is_rejected():
    with pytest.raises(InvalidSpecialty):
        Worker.register(uuid4(), "Ana", "surgeon")


def test_worker_user_id_is_optional():
    assert Worker.register(uuid4(), "Ana", "dentist").user_id is None
    user_id = uuid4()
    assert Worker.register(uuid4(), "Ana", "dentist", user_id).user_id == user_id


def test_procedure_requirements_default_to_empty():
    procedure = ProcedureType.register(uuid4(), "P1", "Cleaning", 30)
    assert procedure.required_specialties == []
    assert procedure.required_resource_categories == []
    assert procedure.required_equipment == []


def test_procedure_validates_all_requirement_lists():
    procedure = ProcedureType.register(
        uuid4(), "P1", "Cleaning", 30,
        ["dentist", "auxiliar"], ["consumable", "equipment"], ["ultrasonic scaler"],
    )
    assert procedure.required_specialties == [WorkerSpecialty.DENTIST, WorkerSpecialty.AUXILIAR]
    assert procedure.required_resource_categories == [ResourceCategory.CONSUMABLE, ResourceCategory.EQUIPMENT]
    assert procedure.required_equipment == ["ultrasonic scaler"]


def test_procedure_rejects_invalid_requirement_codes():
    with pytest.raises(InvalidSpecialty):
        ProcedureType.register(uuid4(), "P1", "Cleaning", 30, required_specialties=["surgeon"])
    with pytest.raises(InvalidResourceCategory):
        ProcedureType.register(uuid4(), "P1", "Cleaning", 30, required_resource_categories=["unknown"])


def test_non_positive_duration_is_rejected():
    for duration in (0, -1):
        with pytest.raises(InvalidDuration):
            ProcedureType.register(uuid4(), "P1", "Cleaning", duration)


def test_change_requirements_revalidates():
    procedure = ProcedureType.register(uuid4(), "P1", "Cleaning", 30)
    with pytest.raises(InvalidSpecialty):
        procedure.change_requirements(["surgeon"], [], [])
