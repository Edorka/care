from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from care.domain.clinic import Clinic, ClinicLocal, ClinicNotFound, LocalNotFound
from care.infrastructure.persistence.models import (
    ClinicLocalModel,
    ClinicModel,
    clinic_to_domain,
    clinic_to_model,
    local_to_domain,
    local_to_model,
)


class SqlClinicRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, clinic: Clinic) -> None:
        self.session.add(clinic_to_model(clinic))
        self.session.commit()

    def get(self, clinic_id: UUID) -> Clinic:
        return clinic_to_domain(self._model_or_raise(clinic_id))

    def list(self) -> list[Clinic]:
        models = self.session.scalars(select(ClinicModel).order_by(ClinicModel.name)).all()
        return [clinic_to_domain(model) for model in models]

    def save(self, clinic: Clinic) -> None:
        model = self._model_or_raise(clinic.id)
        model.name = clinic.name
        model.brand_color = clinic.brand_color
        self.session.commit()

    def delete(self, clinic_id: UUID) -> None:
        self.session.delete(self._model_or_raise(clinic_id))
        self.session.commit()

    def _model_or_raise(self, clinic_id: UUID) -> ClinicModel:
        model = self.session.get(ClinicModel, str(clinic_id))
        if model is None:
            raise ClinicNotFound(str(clinic_id))
        return model


class SqlClinicLocalRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, local: ClinicLocal) -> None:
        self.session.add(local_to_model(local))
        self.session.commit()

    def get(self, clinic_id: UUID, local_id: UUID) -> ClinicLocal:
        return local_to_domain(self._model_or_raise(clinic_id, local_id))

    def get_by_url_name(self, clinic_id: UUID, url_name: str) -> ClinicLocal:
        model = self.session.scalar(
            select(ClinicLocalModel).where(
                ClinicLocalModel.clinic_id == str(clinic_id),
                ClinicLocalModel.url_name == url_name,
            )
        )
        if model is None:
            raise LocalNotFound(url_name)
        return local_to_domain(model)

    def url_name_exists(self, clinic_id: UUID, url_name: str, excluding_id: UUID | None = None) -> bool:
        query = select(ClinicLocalModel.id).where(
            ClinicLocalModel.clinic_id == str(clinic_id),
            ClinicLocalModel.url_name == url_name,
        )
        if excluding_id is not None:
            query = query.where(ClinicLocalModel.id != str(excluding_id))
        return self.session.scalar(query) is not None

    def list_for_clinic(self, clinic_id: UUID) -> list[ClinicLocal]:
        query = select(ClinicLocalModel).where(ClinicLocalModel.clinic_id == str(clinic_id)).order_by(ClinicLocalModel.name)
        return [local_to_domain(model) for model in self.session.scalars(query).all()]

    def save(self, local: ClinicLocal) -> None:
        model = self._model_or_raise(local.clinic_id, local.id)
        model.name = local.name
        model.telephone = local.telephone
        model.url_name = local.url_name
        model.address = local.address
        self.session.commit()

    def delete(self, clinic_id: UUID, local_id: UUID) -> None:
        self.session.delete(self._model_or_raise(clinic_id, local_id))
        self.session.commit()

    def _model_or_raise(self, clinic_id: UUID, local_id: UUID) -> ClinicLocalModel:
        model = self.session.get(ClinicLocalModel, str(local_id))
        if model is None or model.clinic_id != str(clinic_id):
            raise LocalNotFound(str(local_id))
        return model
