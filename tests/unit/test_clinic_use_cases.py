from uuid import uuid4

import pytest

from care.application import clinic_use_cases as use_cases
from care.domain.clinic import Clinic, ClinicLocal, ClinicNotFound, LocalNotFound


class FakeClinicRepository:
    def __init__(self):
        self.stored = {}

    def add(self, clinic):
        self.stored[clinic.id] = clinic

    def get(self, clinic_id):
        if clinic_id not in self.stored:
            raise ClinicNotFound(str(clinic_id))
        return self.stored[clinic_id]

    def list(self):
        return sorted(self.stored.values(), key=lambda clinic: clinic.name)

    def save(self, clinic):
        self.stored[clinic.id] = clinic

    def delete(self, clinic_id):
        if clinic_id not in self.stored:
            raise ClinicNotFound(str(clinic_id))
        del self.stored[clinic_id]


class FakeClinicLocalRepository:
    def __init__(self):
        self.stored = {}

    def add(self, local):
        self.stored[local.id] = local

    def get(self, clinic_id, local_id):
        local = self.stored.get(local_id)
        if local is None or local.clinic_id != clinic_id:
            raise LocalNotFound(str(local_id))
        return local

    def list_for_clinic(self, clinic_id):
        return sorted((local for local in self.stored.values() if local.clinic_id == clinic_id), key=lambda local: local.name)

    def save(self, local):
        self.stored[local.id] = local

    def delete(self, clinic_id, local_id):
        self.get(clinic_id, local_id)
        del self.stored[local_id]


@pytest.fixture
def clinics():
    return FakeClinicRepository()


@pytest.fixture
def locals_():
    return FakeClinicLocalRepository()


def test_create_and_list_clinics(clinics):
    use_cases.create_clinic(clinics, "Beta", "#000000")
    use_cases.create_clinic(clinics, "Alfa", "#111111")
    assert [clinic.name for clinic in use_cases.list_clinics(clinics)] == ["Alfa", "Beta"]


def test_update_clinic_applies_only_given_fields(clinics):
    clinic = use_cases.create_clinic(clinics, "Alfa", "#111111")
    updated = use_cases.update_clinic(clinics, clinic.id, name=None, brand_color="#222222")
    assert updated.name == "Alfa"
    assert updated.brand_color == "#222222"


def test_delete_missing_clinic_raises_not_found(clinics):
    with pytest.raises(ClinicNotFound):
        use_cases.delete_clinic(clinics, uuid4())


def test_add_local_requires_existing_clinic(clinics, locals_):
    with pytest.raises(ClinicNotFound):
        use_cases.add_local(clinics, locals_, uuid4(), "Centro", "+34910000000")


def test_local_crud_flow(clinics, locals_):
    clinic = use_cases.create_clinic(clinics, "Alfa", "#111111")
    second = use_cases.add_local(clinics, locals_, clinic.id, "Beta", "+34910000001")
    first = use_cases.add_local(clinics, locals_, clinic.id, "Alfa", "+34910000002")
    assert [local.name for local in use_cases.list_locals(clinics, locals_, clinic.id)] == ["Alfa", "Beta"]
    use_cases.update_local(locals_, clinic.id, second.id, name=None, telephone="+34910000009")
    assert use_cases.get_local(locals_, clinic.id, second.id).telephone == "+34910000009"
    use_cases.delete_local(locals_, clinic.id, first.id)
    with pytest.raises(LocalNotFound):
        use_cases.get_local(locals_, clinic.id, first.id)
