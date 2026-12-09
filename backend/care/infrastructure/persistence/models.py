from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from care.domain.clinic import Clinic, ClinicLocal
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
    address: Mapped[str | None] = mapped_column(String(200), nullable=True)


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
        address=local.address,
    )


def local_to_domain(model: ClinicLocalModel) -> ClinicLocal:
    return ClinicLocal(
        id=UUID(model.id),
        clinic_id=UUID(model.clinic_id),
        name=model.name,
        telephone=model.telephone,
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
