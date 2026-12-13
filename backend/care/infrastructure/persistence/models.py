import json
from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from care.application.ports import AuditEvent
from care.domain.appointment import Appointment
from care.domain.clinic import Clinic, ClinicLocal
from care.domain.clinic_catalog import (
    Patient,
    ProcedureType,
    Resource,
    ResourceCategory,
    Room,
    RoomCapability,
    Unit,
    Worker,
    WorkerSpecialty,
)
from care.domain.consumption import Consumption, ConsumptionStatus
from care.domain.user import Role, User


class Base(DeclarativeBase):
    pass


class ClinicModel(Base):
    __tablename__ = "clinics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    brand_color: Mapped[str] = mapped_column(String(7), nullable=False)
    locals: Mapped[list["ClinicLocalModel"]] = relationship(cascade="all, delete-orphan")


class ClinicLocalModel(Base):
    __tablename__ = "clinic_locals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    clinic_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    telephone: Mapped[str] = mapped_column(String(40), nullable=False)
    url_name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str | None] = mapped_column(String(200), nullable=True)


def date_to_string(value: date) -> str:
    return value.isoformat()


def string_to_date(value: str) -> date:
    return date.fromisoformat(value)


def optional_date_to_string(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def optional_string_to_date(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def codes_to_string(values: list) -> str:
    return json.dumps([value.value if hasattr(value, "value") else value for value in values])


def string_to_codes(value: str) -> list[str]:
    return json.loads(value)


class PatientModel(Base):
    __tablename__ = "patients"
    __table_args__ = (UniqueConstraint("local_id", "clinical_record_number", name="uq_patients_record_number"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    clinical_record_number: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class RoomModel(Base):
    __tablename__ = "rooms"
    __table_args__ = (UniqueConstraint("local_id", "code", name="uq_rooms_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    active: Mapped[bool] = mapped_column(nullable=False, default=True)


class RoomCapabilityModel(Base):
    __tablename__ = "room_capabilities"
    __table_args__ = (UniqueConstraint("room_id", "procedure_type_id", name="uq_room_capabilities_room_procedure"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    procedure_type_id: Mapped[str] = mapped_column(String(36), ForeignKey("procedure_types.id", ondelete="CASCADE"), nullable=False)


class ResourceModel(Base):
    __tablename__ = "resources"
    __table_args__ = (UniqueConstraint("local_id", "gtin", "lot", name="uq_resources_batch"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    gtin: Mapped[str] = mapped_column(String(32), nullable=False)
    lot: Mapped[str] = mapped_column(String(40), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    production_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    reception_date: Mapped[str] = mapped_column(String(10), nullable=False)
    max_units: Mapped[int] = mapped_column(Integer, nullable=False)
    units_left: Mapped[int] = mapped_column(Integer, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)


class ConsumptionModel(Base):
    __tablename__ = "consumptions"
    __table_args__ = (Index("ix_consumptions_appointment", "appointment_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    appointment_id: Mapped[str] = mapped_column(String(36), ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(36), ForeignKey("resources.id", ondelete="CASCADE"), nullable=False)
    units: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    reserved_at: Mapped[str] = mapped_column(String(40), nullable=False)
    used_at: Mapped[str | None] = mapped_column(String(40), nullable=True)


class WorkerModel(Base):
    __tablename__ = "workers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    specialty: Mapped[str] = mapped_column(String(32), nullable=False)
    active: Mapped[bool] = mapped_column(nullable=False, default=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class ProcedureTypeModel(Base):
    __tablename__ = "procedure_types"
    __table_args__ = (UniqueConstraint("local_id", "code", name="uq_procedure_types_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(nullable=False)
    required_specialties: Mapped[str] = mapped_column(Text, nullable=False)
    required_resource_categories: Mapped[str] = mapped_column(Text, nullable=False)
    required_equipment: Mapped[str] = mapped_column(Text, nullable=False)


class AppointmentModel(Base):
    __tablename__ = "appointments"
    __table_args__ = (Index("ix_appointments_local_starts", "local_id", "starts_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    local_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinic_locals.id", ondelete="CASCADE"), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    procedure_type_id: Mapped[str] = mapped_column(String(36), nullable=False)
    worker_id: Mapped[str] = mapped_column(String(36), nullable=False)
    room_id: Mapped[str] = mapped_column(String(36), nullable=False)
    starts_at: Mapped[str] = mapped_column(String(40), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)


class UsedRefreshTokenModel(Base):
    __tablename__ = "used_refresh_tokens"

    jti: Mapped[str] = mapped_column(String(36), primary_key=True)
    expires_at: Mapped[str] = mapped_column(String(40), nullable=False)


class AuditEventModel(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    occurred_at: Mapped[str] = mapped_column(String(40), nullable=False)


class UserModel(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="uq_users_email"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    surname: Mapped[str] = mapped_column(String(120), nullable=False)
    clinic_id: Mapped[str] = mapped_column(String(36), ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    password_updated_at: Mapped[str] = mapped_column(String(40), nullable=False)
    deactivated_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    creator_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


def clinic_to_model(clinic: Clinic) -> ClinicModel:
    return ClinicModel(id=str(clinic.id), name=clinic.name, brand_color=clinic.brand_color)


def clinic_to_domain(model: ClinicModel) -> Clinic:
    return Clinic(id=UUID(model.id), name=model.name, brand_color=model.brand_color)


def local_to_model(local: ClinicLocal) -> ClinicLocalModel:
    return ClinicLocalModel(
        id=str(local.id),
        clinic_id=str(local.clinic_id),
        name=local.name,
        telephone=local.telephone,
        url_name=local.url_name,
        address=local.address,
    )


def local_to_domain(model: ClinicLocalModel) -> ClinicLocal:
    return ClinicLocal(
        id=UUID(model.id),
        clinic_id=UUID(model.clinic_id),
        name=model.name,
        telephone=model.telephone,
        url_name=model.url_name,
        address=model.address,
    )


def timestamp_to_string(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def string_to_timestamp(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value)


def user_to_model(user: User) -> UserModel:
    return UserModel(
        id=str(user.id),
        name=user.name,
        surname=user.surname,
        clinic_id=str(user.clinic_id),
        role=user.role.value,
        email=user.email,
        password_hash=user.password_hash,
        created_at=timestamp_to_string(user.created_at),
        password_updated_at=timestamp_to_string(user.password_updated_at),
        deactivated_at=timestamp_to_string(user.deactivated_at),
        creator_id=None if user.creator_id is None else str(user.creator_id),
    )


def patient_to_model(patient: Patient) -> PatientModel:
    return PatientModel(
        id=str(patient.id),
        local_id=str(patient.local_id),
        clinical_record_number=patient.clinical_record_number,
        created_at=timestamp_to_string(patient.created_at),
    )


def patient_to_domain(model: PatientModel) -> Patient:
    return Patient(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        clinical_record_number=model.clinical_record_number,
        created_at=string_to_timestamp(model.created_at),
    )


def room_to_model(room: Room) -> RoomModel:
    return RoomModel(
        id=str(room.id),
        local_id=str(room.local_id),
        code=room.code,
        name=room.name,
        active=room.active,
    )


def room_to_domain(model: RoomModel) -> Room:
    return Room(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        code=model.code,
        name=model.name,
        active=model.active,
    )


def room_capability_to_model(capability: RoomCapability) -> RoomCapabilityModel:
    return RoomCapabilityModel(
        id=str(capability.id),
        local_id=str(capability.local_id),
        room_id=str(capability.room_id),
        procedure_type_id=str(capability.procedure_type_id),
    )


def room_capability_to_domain(model: RoomCapabilityModel) -> RoomCapability:
    return RoomCapability(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        room_id=UUID(model.room_id),
        procedure_type_id=UUID(model.procedure_type_id),
    )


def resource_to_model(resource: Resource) -> ResourceModel:
    return ResourceModel(
        id=str(resource.id),
        local_id=str(resource.local_id),
        gtin=resource.gtin,
        lot=resource.lot,
        category=resource.category.value,
        production_date=optional_date_to_string(resource.production_date),
        due_date=optional_date_to_string(resource.due_date),
        reception_date=date_to_string(resource.reception_date),
        max_units=resource.max_units,
        units_left=resource.units_left,
        unit=resource.unit.value,
    )


def resource_to_domain(model: ResourceModel) -> Resource:
    return Resource(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        gtin=model.gtin,
        lot=model.lot,
        category=ResourceCategory(model.category),
        production_date=optional_string_to_date(model.production_date),
        due_date=optional_string_to_date(model.due_date),
        reception_date=string_to_date(model.reception_date),
        max_units=model.max_units,
        units_left=model.units_left,
        unit=Unit(model.unit),
    )


def consumption_to_model(consumption: Consumption) -> ConsumptionModel:
    return ConsumptionModel(
        id=str(consumption.id),
        appointment_id=str(consumption.appointment_id),
        resource_id=str(consumption.resource_id),
        units=consumption.units,
        status=consumption.status.value,
        reserved_at=timestamp_to_string(consumption.reserved_at),
        used_at=timestamp_to_string(consumption.used_at),
    )


def consumption_to_domain(model: ConsumptionModel) -> Consumption:
    return Consumption(
        id=UUID(model.id),
        appointment_id=UUID(model.appointment_id),
        resource_id=UUID(model.resource_id),
        units=model.units,
        status=ConsumptionStatus(model.status),
        reserved_at=string_to_timestamp(model.reserved_at),
        used_at=string_to_timestamp(model.used_at),
    )


def worker_to_model(worker: Worker) -> WorkerModel:
    return WorkerModel(
        id=str(worker.id),
        local_id=str(worker.local_id),
        name=worker.name,
        specialty=worker.specialty.value,
        active=worker.active,
        user_id=None if worker.user_id is None else str(worker.user_id),
    )


def worker_to_domain(model: WorkerModel) -> Worker:
    return Worker(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        name=model.name,
        specialty=WorkerSpecialty(model.specialty),
        active=model.active,
        user_id=None if model.user_id is None else UUID(model.user_id),
    )


def procedure_to_model(procedure: ProcedureType) -> ProcedureTypeModel:
    return ProcedureTypeModel(
        id=str(procedure.id),
        local_id=str(procedure.local_id),
        code=procedure.code,
        name=procedure.name,
        duration_minutes=procedure.duration_minutes,
        required_specialties=codes_to_string(procedure.required_specialties),
        required_resource_categories=codes_to_string(procedure.required_resource_categories),
        required_equipment=codes_to_string(procedure.required_equipment),
    )


def procedure_to_domain(model: ProcedureTypeModel) -> ProcedureType:
    return ProcedureType(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        code=model.code,
        name=model.name,
        duration_minutes=model.duration_minutes,
        required_specialties=[WorkerSpecialty(value) for value in string_to_codes(model.required_specialties)],
        required_resource_categories=[ResourceCategory(value) for value in string_to_codes(model.required_resource_categories)],
        required_equipment=string_to_codes(model.required_equipment),
    )


def audit_event_to_model(event: AuditEvent) -> AuditEventModel:
    return AuditEventModel(
        id=str(uuid4()),
        actor_id=str(event.actor_id),
        action=event.action,
        entity_type=event.entity_type,
        entity_id=str(event.entity_id),
        occurred_at=timestamp_to_string(event.occurred_at),
    )


def user_to_domain(model: UserModel) -> User:
    return User(
        id=UUID(model.id),
        name=model.name,
        surname=model.surname,
        clinic_id=UUID(model.clinic_id),
        role=Role(model.role),
        email=model.email,
        password_hash=model.password_hash,
        created_at=string_to_timestamp(model.created_at),
        password_updated_at=string_to_timestamp(model.password_updated_at),
        deactivated_at=string_to_timestamp(model.deactivated_at),
        creator_id=None if model.creator_id is None else UUID(model.creator_id),
    )


def appointment_to_model(appointment: Appointment) -> AppointmentModel:
    return AppointmentModel(
        id=str(appointment.id),
        local_id=str(appointment.local_id),
        patient_id=str(appointment.patient_id),
        procedure_type_id=str(appointment.procedure_type_id),
        worker_id=str(appointment.worker_id),
        room_id=str(appointment.room_id),
        starts_at=timestamp_to_string(appointment.starts_at),
        duration_minutes=appointment.duration_minutes,
    )


def appointment_to_domain(model: AppointmentModel) -> Appointment:
    return Appointment(
        id=UUID(model.id),
        local_id=UUID(model.local_id),
        patient_id=UUID(model.patient_id),
        procedure_type_id=UUID(model.procedure_type_id),
        worker_id=UUID(model.worker_id),
        room_id=UUID(model.room_id),
        starts_at=string_to_timestamp(model.starts_at),
        duration_minutes=model.duration_minutes,
    )
