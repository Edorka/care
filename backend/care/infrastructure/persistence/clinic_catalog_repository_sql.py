from datetime import date
from typing import Callable
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from care.application.ports import AuditEvent
from care.domain.appointment import AppointmentNotFound
from care.domain.clinic_catalog import (
    BatchExists,
    ClinicalRecordNumberExists,
    Patient,
    PatientNotFound,
    ProcedureCodeExists,
    ProcedureNotFound,
    ProcedureType,
    Resource,
    ResourceNotFound,
    Room,
    RoomCapability,
    RoomCodeExists,
    RoomNotFound,
    Worker,
    WorkerNotFound,
)
from care.domain.consumption import Consumption
from care.infrastructure.persistence.models import (
    AppointmentModel,
    AuditEventModel,
    ConsumptionModel,
    PatientModel,
    RoomCapabilityModel,
    ProcedureTypeModel,
    ResourceModel,
    RoomModel,
    WorkerModel,
    appointment_to_domain,
    appointment_to_model,
    audit_event_to_model,
    codes_to_string,
    consumption_to_domain,
    consumption_to_model,
    patient_to_domain,
    patient_to_model,
    procedure_to_domain,
    procedure_to_model,
    resource_to_domain,
    resource_to_model,
    room_capability_to_domain,
    room_capability_to_model,
    timestamp_to_string,
    room_to_domain,
    room_to_model,
    worker_to_domain,
    worker_to_model,
)


class SqlLocalScopedRepository:
    model: type
    not_found: type[Exception]
    conflict: type[Exception] | None = None
    to_model: Callable
    to_domain: Callable
    assign: Callable
    order_by: str = "id"

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, entity) -> None:
        try:
            self.session.add(self.to_model(entity))
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            if self.conflict is not None:
                raise self.conflict() from None
            raise

    def get(self, local_id: UUID, entity_id: UUID):
        return self.to_domain(self._model_or_raise(local_id, entity_id))

    def list_for_local(self, local_id: UUID) -> list:
        query = (
            select(self.model)
            .where(self.model.local_id == str(local_id))
            .order_by(getattr(self.model, self.order_by))
        )
        return [self.to_domain(model) for model in self.session.scalars(query).all()]

    def save(self, entity) -> None:
        model = self._model_or_raise(entity.local_id, entity.id)
        self.assign(model, entity)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            if self.conflict is not None:
                raise self.conflict() from None
            raise

    def delete(self, local_id: UUID, entity_id: UUID) -> None:
        self.session.delete(self._model_or_raise(local_id, entity_id))
        self.session.commit()

    def _model_or_raise(self, local_id: UUID, entity_id: UUID):
        model = self.session.get(self.model, str(entity_id))
        if model is None or model.local_id != str(local_id):
            raise self.not_found(str(entity_id))
        return model


class SqlPatientRepository(SqlLocalScopedRepository):
    model = PatientModel
    not_found = PatientNotFound
    conflict = ClinicalRecordNumberExists
    to_model = staticmethod(patient_to_model)
    to_domain = staticmethod(patient_to_domain)
    order_by = "clinical_record_number"

    @staticmethod
    def assign(model, patient: Patient) -> None:
        model.clinical_record_number = patient.clinical_record_number


class SqlRoomRepository(SqlLocalScopedRepository):
    model = RoomModel
    not_found = RoomNotFound
    conflict = RoomCodeExists
    to_model = staticmethod(room_to_model)
    to_domain = staticmethod(room_to_domain)
    order_by = "code"

    @staticmethod
    def assign(model, room: Room) -> None:
        model.code = room.code
        model.name = room.name
        model.active = room.active


class SqlRoomCapabilityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_for_room(self, local_id: UUID, room_id: UUID) -> list[RoomCapability]:
        query = (
            select(RoomCapabilityModel)
            .where(RoomCapabilityModel.local_id == str(local_id), RoomCapabilityModel.room_id == str(room_id))
            .order_by(RoomCapabilityModel.procedure_type_id)
        )
        return [room_capability_to_domain(model) for model in self.session.scalars(query).all()]

    def replace_for_room(self, local_id: UUID, room_id: UUID, procedure_type_ids: list[UUID]) -> list[RoomCapability]:
        existing = self.session.scalars(
            select(RoomCapabilityModel).where(
                RoomCapabilityModel.local_id == str(local_id), RoomCapabilityModel.room_id == str(room_id)
            )
        ).all()
        for model in existing:
            self.session.delete(model)
        self.session.flush()
        capabilities = [
            RoomCapability.register(local_id, room_id, procedure_type_id) for procedure_type_id in dict.fromkeys(procedure_type_ids)
        ]
        for capability in capabilities:
            self.session.add(room_capability_to_model(capability))
        self.session.commit()
        return capabilities


class SqlResourceRepository(SqlLocalScopedRepository):
    model = ResourceModel
    not_found = ResourceNotFound
    conflict = BatchExists
    to_model = staticmethod(resource_to_model)
    to_domain = staticmethod(resource_to_domain)
    order_by = "lot"

    @staticmethod
    def assign(model, resource: Resource) -> None:
        model.gtin = resource.gtin
        model.lot = resource.lot
        model.category = resource.category.value
        model.production_date = None if resource.production_date is None else resource.production_date.isoformat()
        model.due_date = None if resource.due_date is None else resource.due_date.isoformat()
        model.max_units = resource.max_units
        model.units_left = resource.units_left
        model.unit = resource.unit.value

    def reserve(self, local_id: UUID, resource_id: UUID, units: int) -> bool:
        result = self.session.execute(
            update(ResourceModel)
            .where(
                ResourceModel.id == str(resource_id),
                ResourceModel.local_id == str(local_id),
                ResourceModel.units_left >= units,
            )
            .values(units_left=ResourceModel.units_left - units)
        )
        if result.rowcount == 0:
            self.session.rollback()
            return False
        self.session.commit()
        return True


class SqlConsumptionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, consumption: Consumption) -> None:
        self.session.add(consumption_to_model(consumption))
        self.session.commit()

    def get(self, appointment_id: UUID, consumption_id: UUID) -> Consumption:
        model = self.session.get(ConsumptionModel, str(consumption_id))
        if model is None or model.appointment_id != str(appointment_id):
            raise ResourceNotFound(str(consumption_id))
        return consumption_to_domain(model)

    def list_for_appointment(self, appointment_id: UUID) -> list[Consumption]:
        query = (
            select(ConsumptionModel)
            .where(ConsumptionModel.appointment_id == str(appointment_id))
            .order_by(ConsumptionModel.id)
        )
        return [consumption_to_domain(model) for model in self.session.scalars(query).all()]

    def save(self, consumption: Consumption) -> None:
        model = self.session.get(ConsumptionModel, str(consumption.id))
        if model is None:
            raise ResourceNotFound(str(consumption.id))
        model.units = consumption.units
        model.status = consumption.status.value
        model.used_at = timestamp_to_string(consumption.used_at)
        self.session.commit()

    def delete(self, consumption: Consumption) -> None:
        model = self.session.get(ConsumptionModel, str(consumption.id))
        if model is not None:
            self.session.delete(model)
            self.session.commit()


class SqlWorkerRepository(SqlLocalScopedRepository):
    model = WorkerModel
    not_found = WorkerNotFound
    to_model = staticmethod(worker_to_model)
    to_domain = staticmethod(worker_to_domain)
    order_by = "name"

    @staticmethod
    def assign(model, worker: Worker) -> None:
        model.name = worker.name
        model.specialty = worker.specialty.value
        model.active = worker.active
        model.user_id = None if worker.user_id is None else str(worker.user_id)


class SqlProcedureTypeRepository(SqlLocalScopedRepository):
    model = ProcedureTypeModel
    not_found = ProcedureNotFound
    conflict = ProcedureCodeExists
    to_model = staticmethod(procedure_to_model)
    to_domain = staticmethod(procedure_to_domain)
    order_by = "code"

    @staticmethod
    def assign(model, procedure: ProcedureType) -> None:
        model.code = procedure.code
        model.name = procedure.name
        model.duration_minutes = procedure.duration_minutes
        model.required_specialties = codes_to_string(procedure.required_specialties)
        model.required_resource_categories = codes_to_string(procedure.required_resource_categories)
        model.required_equipment = codes_to_string(procedure.required_equipment)


class SqlAppointmentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, appointment) -> None:
        self.session.add(appointment_to_model(appointment))
        self.session.commit()

    def save(self, appointment) -> None:
        model = self.session.get(AppointmentModel, str(appointment.id))
        if model is None or model.local_id != str(appointment.local_id):
            raise AppointmentNotFound(str(appointment.id))
        model.patient_id = str(appointment.patient_id)
        model.procedure_type_id = str(appointment.procedure_type_id)
        model.worker_id = str(appointment.worker_id)
        model.room_id = str(appointment.room_id)
        model.starts_at = timestamp_to_string(appointment.starts_at)
        model.duration_minutes = appointment.duration_minutes
        self.session.commit()

    def get(self, local_id: UUID, appointment_id: UUID):
        model = self.session.get(AppointmentModel, str(appointment_id))
        if model is None or model.local_id != str(local_id):
            raise AppointmentNotFound(str(appointment_id))
        return appointment_to_domain(model)

    def list_for_local(self, local_id: UUID) -> list:
        query = select(AppointmentModel).where(AppointmentModel.local_id == str(local_id)).order_by(AppointmentModel.starts_at)
        return [appointment_to_domain(model) for model in self.session.scalars(query).all()]

    def list_for_date(self, local_id: UUID, day: date) -> list:
        prefix = day.isoformat()
        query = (
            select(AppointmentModel)
            .where(AppointmentModel.local_id == str(local_id), AppointmentModel.starts_at.like(f"{prefix}%"))
            .order_by(AppointmentModel.starts_at)
        )
        return [appointment_to_domain(model) for model in self.session.scalars(query).all()]

    def delete(self, local_id: UUID, appointment_id: UUID) -> None:
        model = self.session.get(AppointmentModel, str(appointment_id))
        if model is None or model.local_id != str(local_id):
            raise AppointmentNotFound(str(appointment_id))
        self.session.delete(model)
        self.session.commit()


class SqlAuditEventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, event: AuditEvent) -> None:
        self.session.add(audit_event_to_model(event))
        self.session.commit()

    def add_many(self, events: list[AuditEvent]) -> None:
        for event in events:
            self.session.add(audit_event_to_model(event))
        if events:
            self.session.commit()
