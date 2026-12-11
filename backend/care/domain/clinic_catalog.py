from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from care.domain.clinic import ensure_name


class ResourceCategory(StrEnum):
    CONSUMABLE = "consumable"
    INSTRUMENT = "instrument"
    EQUIPMENT = "equipment"
    MATERIAL = "material"
    MEDICAMENT = "medicament"


class Unit(StrEnum):
    ML = "ml"
    LITER = "l"
    PILLS = "pills"
    UNIT = "unit"


class WorkerSpecialty(StrEnum):
    ADMINISTRATIVE = "administrative"
    AUXILIAR = "auxiliar"
    ORTHODONTIST = "orthodontist"
    DENTIST = "dentist"


class PatientNotFound(Exception):
    pass


class RoomNotFound(Exception):
    pass


class ResourceNotFound(Exception):
    pass


class ProcedureNotFound(Exception):
    pass


class WorkerNotFound(Exception):
    pass


class InvalidClinicalRecordNumber(ValueError):
    pass


class ClinicalRecordNumberExists(Exception):
    pass


class RoomCodeExists(Exception):
    pass


class ProcedureCodeExists(Exception):
    pass


class BarcodeExists(Exception):
    pass


class BatchExists(Exception):
    pass


class InvalidResourceDates(ValueError):
    pass


class InvalidResourceCategory(ValueError):
    pass


class InvalidSpecialty(ValueError):
    pass


class InvalidDuration(ValueError):
    pass


class InvalidPackageInfo(ValueError):
    pass


class InvalidGs1(ValueError):
    pass


class InvalidUnits(ValueError):
    pass


class InsufficientUnits(Exception):
    pass


class ConsumptionAlreadyUsed(Exception):
    pass


class EmptyCode(ValueError):
    pass


def ensure_code(value: str) -> str:
    code = value.strip()
    if not code:
        raise EmptyCode()
    return code


def ensure_clinical_record_number(value: str) -> str:
    try:
        return ensure_code(value)
    except EmptyCode:
        raise InvalidClinicalRecordNumber() from None


def ensure_dates(production_date: date | None, due_date: date | None) -> date | None:
    if due_date is not None and production_date is not None and due_date < production_date:
        raise InvalidResourceDates()
    return due_date


def ensure_unit(value: str) -> Unit:
    try:
        return Unit(value)
    except ValueError:
        raise InvalidUnits() from None


def ensure_resource_category(value: str) -> ResourceCategory:
    try:
        return ResourceCategory(value)
    except ValueError:
        raise InvalidResourceCategory() from None


def ensure_specialty(value: str) -> WorkerSpecialty:
    try:
        return WorkerSpecialty(value)
    except ValueError:
        raise InvalidSpecialty() from None


def ensure_duration(value: int) -> int:
    if value <= 0:
        raise InvalidDuration()
    return value


def ensure_category_list(values: list[str]) -> list[ResourceCategory]:
    return [ensure_resource_category(value) for value in values]


def ensure_specialty_list(values: list[str]) -> list[WorkerSpecialty]:
    return [ensure_specialty(value) for value in values]


def ensure_equipment(values: list[str]) -> list[str]:
    return [ensure_code(value) for value in values]


@dataclass
class Patient:
    id: UUID
    local_id: UUID
    clinical_record_number: str
    created_at: datetime

    @classmethod
    def register(cls, local_id: UUID, clinical_record_number: str) -> "Patient":
        return cls(
            id=uuid4(),
            local_id=local_id,
            clinical_record_number=ensure_clinical_record_number(clinical_record_number),
            created_at=datetime.now(timezone.utc),
        )

    def change_clinical_record_number(self, clinical_record_number: str) -> None:
        self.clinical_record_number = ensure_clinical_record_number(clinical_record_number)


@dataclass
class Room:
    id: UUID
    local_id: UUID
    code: str
    name: str
    active: bool = True

    @classmethod
    def register(cls, local_id: UUID, code: str, name: str) -> "Room":
        return cls(id=uuid4(), local_id=local_id, code=ensure_code(code), name=ensure_name(name))

    def rename(self, name: str) -> None:
        self.name = ensure_name(name)

    def change_active(self, active: bool) -> None:
        self.active = active


@dataclass
class RoomCapability:
    id: UUID
    local_id: UUID
    room_id: UUID
    procedure_type_id: UUID

    @classmethod
    def register(cls, local_id: UUID, room_id: UUID, procedure_type_id: UUID) -> "RoomCapability":
        return cls(id=uuid4(), local_id=local_id, room_id=room_id, procedure_type_id=procedure_type_id)


@dataclass
class Resource:
    id: UUID
    local_id: UUID
    gtin: str
    lot: str
    category: ResourceCategory
    production_date: date | None
    due_date: date | None
    reception_date: date
    max_units: int
    units_left: int
    unit: Unit

    @classmethod
    def register(
        cls,
        local_id: UUID,
        gtin: str,
        lot: str,
        category: str,
        production_date: date | None,
        due_date: date | None,
        reception_date: date,
        max_units: int,
        unit: str,
    ) -> "Resource":
        if max_units <= 0:
            raise InvalidUnits()
        return cls(
            id=uuid4(),
            local_id=local_id,
            gtin=ensure_code(gtin),
            lot=ensure_code(lot),
            category=ensure_resource_category(category),
            production_date=production_date,
            due_date=ensure_dates(production_date, due_date),
            reception_date=reception_date,
            max_units=max_units,
            units_left=max_units,
            unit=ensure_unit(unit),
        )

    def reserve(self, units: int) -> None:
        if units <= 0 or units > self.units_left:
            raise InsufficientUnits()
        self.units_left -= units

    def release(self, units: int) -> None:
        self.units_left = min(self.units_left + units, self.max_units)

    def change_due_date(self, due_date: date | None) -> None:
        self.due_date = ensure_dates(self.production_date, due_date)


@dataclass
class Worker:
    id: UUID
    local_id: UUID
    name: str
    specialty: WorkerSpecialty
    active: bool = True
    user_id: UUID | None = None

    @classmethod
    def register(cls, local_id: UUID, name: str, specialty: str, user_id: UUID | None = None) -> "Worker":
        return cls(
            id=uuid4(),
            local_id=local_id,
            name=ensure_name(name),
            specialty=ensure_specialty(specialty),
            user_id=user_id,
        )

    def rename(self, name: str) -> None:
        self.name = ensure_name(name)

    def change_specialty(self, specialty: str) -> None:
        self.specialty = ensure_specialty(specialty)

    def change_active(self, active: bool) -> None:
        self.active = active

    def link_user(self, user_id: UUID | None) -> None:
        self.user_id = user_id


@dataclass
class ProcedureType:
    id: UUID
    local_id: UUID
    code: str
    name: str
    duration_minutes: int
    required_specialties: list[WorkerSpecialty] = field(default_factory=list)
    required_resource_categories: list[ResourceCategory] = field(default_factory=list)
    required_equipment: list[str] = field(default_factory=list)

    @classmethod
    def register(
        cls,
        local_id: UUID,
        code: str,
        name: str,
        duration_minutes: int,
        required_specialties: list[str] | None = None,
        required_resource_categories: list[str] | None = None,
        required_equipment: list[str] | None = None,
    ) -> "ProcedureType":
        return cls(
            id=uuid4(),
            local_id=local_id,
            code=ensure_code(code),
            name=ensure_name(name),
            duration_minutes=ensure_duration(duration_minutes),
            required_specialties=ensure_specialty_list(required_specialties or []),
            required_resource_categories=ensure_category_list(required_resource_categories or []),
            required_equipment=ensure_equipment(required_equipment or []),
        )

    def rename(self, name: str) -> None:
        self.name = ensure_name(name)

    def change_duration(self, duration_minutes: int) -> None:
        self.duration_minutes = ensure_duration(duration_minutes)

    def change_requirements(
        self,
        required_specialties: list[str],
        required_resource_categories: list[str],
        required_equipment: list[str],
    ) -> None:
        self.required_specialties = ensure_specialty_list(required_specialties)
        self.required_resource_categories = ensure_category_list(required_resource_categories)
        self.required_equipment = ensure_equipment(required_equipment)
