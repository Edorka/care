from datetime import date
from uuid import uuid4

import pytest

from care.domain.consumption import Consumption, ConsumptionStatus
from care.domain.clinic_catalog import (
    InsufficientUnits,
    InvalidClinicalRecordNumber,
    InvalidDuration,
    InvalidResourceCategory,
    InvalidResourceDates,
    InvalidSpecialty,
    InvalidUnits,
    Patient,
    ProcedureType,
    Resource,
    ResourceCategory,
    Room,
    Unit,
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


def make_resource(category="consumable", production=None, due=None, max_units=20):
    return Resource.register(uuid4(), "03453120000011", "L1", category, production, due, date(2026, 1, 1), max_units, "pills")


def test_resource_starts_with_all_units_available():
    resource = make_resource()
    assert resource.gtin == "03453120000011"
    assert resource.lot == "L1"
    assert resource.category == ResourceCategory.CONSUMABLE
    assert resource.unit == Unit.PILLS
    assert resource.max_units == 20 and resource.units_left == 20
    assert resource.due_date is None


def test_resource_due_date_equal_to_production_is_valid():
    resource = make_resource(production=date(2026, 1, 1), due=date(2026, 1, 1))
    assert resource.due_date == date(2026, 1, 1)


def test_due_date_before_production_is_rejected():
    with pytest.raises(InvalidResourceDates):
        make_resource(production=date(2026, 2, 1), due=date(2026, 1, 1))


def test_change_due_date_revalidates():
    resource = make_resource(production=date(2026, 1, 1))
    with pytest.raises(InvalidResourceDates):
        resource.change_due_date(date(2025, 12, 31))


def test_non_positive_max_units_is_rejected():
    with pytest.raises(InvalidUnits):
        make_resource(max_units=0)


def test_unknown_resource_category_is_rejected():
    with pytest.raises(InvalidResourceCategory):
        make_resource(category="unknown")


def test_reserve_and_release_units():
    resource = make_resource()
    resource.reserve(5)
    assert resource.units_left == 15
    with pytest.raises(InsufficientUnits):
        resource.reserve(16)
    resource.release(3)
    assert resource.units_left == 18
    resource.release(5)
    assert resource.units_left == 20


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


def test_consumption_is_locked_on_registration():
    consumption = Consumption.register(uuid4(), uuid4(), 5)
    assert consumption.status == ConsumptionStatus.LOCKED
    assert consumption.reserved_at is not None and consumption.used_at is None


def test_mark_used_returns_released_units():
    consumption = Consumption.register(uuid4(), uuid4(), 5)
    assert consumption.mark_used(3) == 2
    assert consumption.units == 3
    assert consumption.status == ConsumptionStatus.USED
    assert consumption.used_at is not None


def test_mark_used_more_than_locked_is_rejected():
    consumption = Consumption.register(uuid4(), uuid4(), 5)
    with pytest.raises(InvalidUnits):
        consumption.mark_used(6)
