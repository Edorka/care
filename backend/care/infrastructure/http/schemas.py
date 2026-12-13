from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ClinicCreate(BaseModel):
    name: str = Field(max_length=120)
    brand_color: str


class ClinicUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    brand_color: str | None = None


class ClinicOut(BaseModel):
    id: UUID
    name: str
    brand_color: str


class LocalCreate(BaseModel):
    name: str = Field(max_length=120)
    telephone: str
    address: str | None = Field(default=None, max_length=200)


class LocalUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    telephone: str | None = None
    address: str | None = Field(default=None, max_length=200)


class LocalOut(BaseModel):
    id: UUID
    clinic_id: UUID
    name: str
    telephone: str
    url_name: str
    address: str | None = None


class OwnerCreate(BaseModel):
    name: str = Field(max_length=120)
    surname: str = Field(max_length=120)
    email: str = Field(max_length=320)
    password: str


class ClinicRegister(BaseModel):
    clinic: ClinicCreate
    local: LocalCreate
    owner: OwnerCreate


class RegistrationOut(BaseModel):
    clinic_id: UUID
    local_id: UUID
    owner_id: UUID
    url_name: str


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int


class PatientCreate(BaseModel):
    clinical_record_number: str = Field(max_length=120)


class PatientUpdate(BaseModel):
    clinical_record_number: str = Field(max_length=120)


class PatientOut(BaseModel):
    id: UUID
    local_id: UUID
    clinical_record_number: str
    created_at: str


class RoomCreate(BaseModel):
    code: str = Field(max_length=120)
    name: str = Field(max_length=120)


class RoomUpdate(BaseModel):
    code: str = Field(max_length=120)
    name: str = Field(max_length=120)
    active: bool = True


class RoomOut(BaseModel):
    id: UUID
    local_id: UUID
    code: str
    name: str
    active: bool


class RoomCapabilitiesOut(BaseModel):
    procedure_type_ids: list[UUID]


class RoomCapabilitiesUpdate(BaseModel):
    procedure_type_ids: list[UUID]


class ResourceCreate(BaseModel):
    gtin: str = Field(max_length=32)
    lot: str = Field(max_length=40)
    category: str
    production_date: date | None = None
    due_date: date | None = None
    reception_date: date
    max_units: int
    unit: str


class ResourceUpdate(BaseModel):
    gtin: str = Field(max_length=32)
    lot: str = Field(max_length=40)
    category: str
    production_date: date | None = None
    due_date: date | None = None
    reception_date: date
    max_units: int
    unit: str


class ResourceOut(BaseModel):
    id: UUID
    local_id: UUID
    gtin: str
    lot: str
    category: str
    production_date: date | None = None
    due_date: date | None = None
    reception_date: date
    max_units: int
    units_left: int
    unit: str


class Gs1ScanIn(BaseModel):
    raw: str


class Gs1ScanOut(BaseModel):
    gtin: str
    lot: str
    production_date: date | None = None
    due_date: date | None = None


class AllocationIn(BaseModel):
    resource_id: UUID
    units: int


class ConsumptionOut(BaseModel):
    id: UUID
    appointment_id: UUID
    resource_id: UUID
    units: int
    status: str
    reserved_at: str
    used_at: str | None = None


class ConsumptionUseIn(BaseModel):
    units: int


class WorkerCreate(BaseModel):
    name: str = Field(max_length=120)
    specialty: str
    user_id: UUID | None = None


class WorkerUpdate(BaseModel):
    name: str = Field(max_length=120)
    specialty: str
    active: bool = True
    user_id: UUID | None = None


class WorkerOut(BaseModel):
    id: UUID
    local_id: UUID
    name: str
    specialty: str
    active: bool
    user_id: UUID | None = None


class ProcedureTypeCreate(BaseModel):
    code: str = Field(max_length=120)
    name: str = Field(max_length=120)
    duration_minutes: int
    required_specialties: list[str] = Field(default_factory=list)
    required_resource_categories: list[str] = Field(default_factory=list)
    required_equipment: list[str] = Field(default_factory=list)


class ProcedureTypeUpdate(BaseModel):
    code: str = Field(max_length=120)
    name: str = Field(max_length=120)
    duration_minutes: int
    required_specialties: list[str] = Field(default_factory=list)
    required_resource_categories: list[str] = Field(default_factory=list)
    required_equipment: list[str] = Field(default_factory=list)


class ProcedureTypeOut(BaseModel):
    id: UUID
    local_id: UUID
    code: str
    name: str
    duration_minutes: int
    required_specialties: list[str]
    required_resource_categories: list[str]
    required_equipment: list[str]


class AppointmentCreate(BaseModel):
    patient_id: UUID
    procedure_type_id: UUID
    worker_id: UUID
    room_id: UUID
    starts_at: datetime
    duration_minutes: int | None = None
    allocations: list[AllocationIn] = []


class AppointmentUpdate(BaseModel):
    patient_id: UUID
    procedure_type_id: UUID
    worker_id: UUID
    room_id: UUID
    starts_at: datetime
    duration_minutes: int | None = None
    allocations: list[AllocationIn] | None = None


class AppointmentOut(BaseModel):
    id: UUID
    local_id: UUID
    patient_id: UUID
    procedure_type_id: UUID
    worker_id: UUID
    room_id: UUID
    starts_at: str
    duration_minutes: int
