from uuid import UUID

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from care.domain.clinic import Clinic, ClinicLocal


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


def clinic_to_model(clinic: Clinic) -> ClinicModel:
    return ClinicModel(id=str(clinic.id), name=clinic.name, brand_color=clinic.brand_color)


def clinic_to_domain(model: ClinicModel) -> Clinic:
    return Clinic(id=UUID(model.id), name=model.name, brand_color=model.brand_color)


def local_to_model(local: ClinicLocal) -> ClinicLocalModel:
    return ClinicLocalModel(id=str(local.id), clinic_id=str(local.clinic_id), name=local.name, telephone=local.telephone)


def local_to_domain(model: ClinicLocalModel) -> ClinicLocal:
    return ClinicLocal(id=UUID(model.id), clinic_id=UUID(model.clinic_id), name=model.name, telephone=model.telephone)
