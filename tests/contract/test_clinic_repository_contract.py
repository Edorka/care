from uuid import uuid4

import pytest
from sqlalchemy import func, select

from care.domain.clinic import Clinic, ClinicLocal, ClinicNotFound, LocalNotFound
from care.infrastructure.persistence.clinic_repository_sql import (
    SqlClinicLocalRepository,
    SqlClinicRepository,
)
from care.infrastructure.persistence.models import ClinicLocalModel


@pytest.fixture
def clinics(session_factory):
    with session_factory() as session:
        yield SqlClinicRepository(session)


@pytest.fixture
def locals_(session_factory):
    with session_factory() as session:
        yield SqlClinicLocalRepository(session)


def test_clinic_roundtrip(clinics):
    clinic = Clinic.register("Sonrisas", "#0F8B8D")
    clinics.add(clinic)
    assert clinics.get(clinic.id) == clinic


def test_clinics_are_listed_by_name(clinics):
    clinics.add(Clinic.register("Beta", "#000000"))
    clinics.add(Clinic.register("Alfa", "#111111"))
    assert [clinic.name for clinic in clinics.list()] == ["Alfa", "Beta"]


def test_save_persists_changes(clinics):
    clinic = Clinic.register("Sonrisas", "#0f8b8d")
    clinics.add(clinic)
    clinic.rename("Nueva")
    clinic.recolor("#AABBCC")
    clinics.save(clinic)
    assert clinics.get(clinic.id) == Clinic(id=clinic.id, name="Nueva", brand_color="#aabbcc")


def test_missing_clinic_raises_not_found(clinics):
    with pytest.raises(ClinicNotFound):
        clinics.get(uuid4())
    with pytest.raises(ClinicNotFound):
        clinics.delete(uuid4())


def test_deleting_clinic_cascades_to_locals(clinics, locals_, session_factory):
    clinic = Clinic.register("Sonrisas", "#0f8b8d")
    clinics.add(clinic)
    locals_.add(ClinicLocal.register(clinic.id, "Centro", "+34910000000"))
    clinics.delete(clinic.id)
    with session_factory() as session:
        remaining = session.scalar(select(func.count()).select_from(ClinicLocalModel))
    assert remaining == 0


def test_local_operations_are_scoped_to_their_clinic(clinics, locals_):
    owner = Clinic.register("Owner", "#000000")
    other = Clinic.register("Other", "#111111")
    clinics.add(owner)
    clinics.add(other)
    local = ClinicLocal.register(owner.id, "Centro", "+34910000000")
    locals_.add(local)
    assert locals_.list_for_clinic(other.id) == []
    with pytest.raises(LocalNotFound):
        locals_.get(other.id, local.id)
    with pytest.raises(LocalNotFound):
        locals_.delete(other.id, local.id)


def test_local_save_persists_changes(clinics, locals_):
    clinic = Clinic.register("Owner", "#000000")
    clinics.add(clinic)
    local = ClinicLocal.register(clinic.id, "Centro", "+34910000000")
    locals_.add(local)
    local.change_telephone("+34910000009")
    local.rename("Nuevo Centro")
    locals_.save(local)
    assert locals_.get(clinic.id, local.id).telephone == "+34910000009"
    assert locals_.get(clinic.id, local.id).url_name == "nuevo-centro"


def test_get_by_url_name_is_scoped_to_clinic(clinics, locals_):
    owner = Clinic.register("Owner", "#000000")
    other = Clinic.register("Other", "#111111")
    clinics.add(owner)
    clinics.add(other)
    local = ClinicLocal.register(owner.id, "Centro", "+34910000000")
    locals_.add(local)
    assert locals_.get_by_url_name(owner.id, "centro") == local
    with pytest.raises(LocalNotFound):
        locals_.get_by_url_name(other.id, "centro")


def test_url_name_exists_respects_excluding_id(clinics, locals_):
    clinic = Clinic.register("Owner", "#000000")
    clinics.add(clinic)
    local = ClinicLocal.register(clinic.id, "Centro", "+34910000000")
    locals_.add(local)
    assert locals_.url_name_exists(clinic.id, "centro") is True
    assert locals_.url_name_exists(clinic.id, "centro", local.id) is False
    assert locals_.url_name_exists(clinic.id, "norte") is False


def test_same_slug_is_allowed_in_different_clinics(clinics, locals_):
    owner = Clinic.register("Owner", "#000000")
    other = Clinic.register("Other", "#111111")
    clinics.add(owner)
    clinics.add(other)
    first = ClinicLocal.register(owner.id, "Centro", "+34910000000")
    second = ClinicLocal.register(other.id, "Centro", "+34910000001")
    locals_.add(first)
    locals_.add(second)
    assert first.url_name == second.url_name == "centro"
    assert locals_.get_by_url_name(owner.id, "centro").id == first.id
    assert locals_.get_by_url_name(other.id, "centro").id == second.id
