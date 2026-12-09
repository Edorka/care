import pytest
from sqlalchemy import func, select

from care.domain.clinic import Clinic, ClinicLocal
from care.domain.user import EmailAlreadyExists, Role, User
from care.infrastructure.persistence.clinic_registration_repository_sql import SqlClinicRegistrationRepository
from care.infrastructure.persistence.models import ClinicLocalModel, ClinicModel, UserModel, user_to_domain
from care.infrastructure.persistence.user_repository_sql import ScryptPasswordHasher, SqlUserLookup


@pytest.fixture
def registrations(session_factory):
    with session_factory() as session:
        yield SqlClinicRegistrationRepository(session), session


@pytest.fixture
def hasher():
    return ScryptPasswordHasher()


def stage(email="ana@example.com", password_hash="scrypt$stub"):
    clinic = Clinic.register("Sonrisas", "#0f8b8d")
    return dict(
        clinic=clinic,
        local=ClinicLocal.register(clinic.id, "Centro", "+34910000000"),
        owner=User.register("Ana", "García", clinic.id, email, password_hash),
    )


def test_atomic_registration_persists_all_three_rows(registrations, hasher):
    repository, session = registrations
    fields = stage(password_hash=hasher.hash("ValidPass12!"))
    repository.add(**fields)

    assert session.scalar(select(func.count()).select_from(ClinicModel)) == 1
    assert session.scalar(select(func.count()).select_from(ClinicLocalModel)) == 1
    stored = session.scalar(select(UserModel))
    assert stored.email == "ana@example.com"
    assert stored.role == Role.OWNER.value
    assert stored.creator_id is None
    assert hasher.verify("ValidPass12!", stored.password_hash)


def test_user_roundtrip_preserves_lifecycle_fields(registrations):
    repository, session = registrations
    fields = stage()
    fields["owner"].deactivate()
    repository.add(**fields)
    loaded = user_to_domain(session.get(UserModel, str(fields["owner"].id)))
    assert not loaded.is_active
    assert loaded.created_at == fields["owner"].created_at
    assert loaded.password_updated_at == fields["owner"].password_updated_at
    loaded.reactivate()
    assert loaded.is_active


def test_lookup_by_normalized_email_returns_the_user(registrations, hasher):
    repository, session = registrations
    fields = stage(password_hash=hasher.hash("ValidPass12!"))
    repository.add(**fields)

    found = SqlUserLookup(session).get_by_email("ana@example.com")
    assert found.id == fields["owner"].id
    assert found.role == Role.OWNER
    assert hasher.verify("ValidPass12!", found.password_hash)


def test_lookup_returns_none_for_unknown_email(registrations):
    _repository, session = registrations
    assert SqlUserLookup(session).get_by_email("missing@example.com") is None


def test_duplicate_email_rolls_back_every_row(registrations):
    repository, session = registrations
    repository.add(**stage())
    with pytest.raises(EmailAlreadyExists):
        repository.add(**stage())
    assert session.scalar(select(func.count()).select_from(ClinicModel)) == 1
    assert session.scalar(select(func.count()).select_from(ClinicLocalModel)) == 1
    assert session.scalar(select(func.count()).select_from(UserModel)) == 1
