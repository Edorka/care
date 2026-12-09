from uuid import UUID

from care.domain.clinic import Clinic, ClinicLocal, slugify
from care.domain.clinic_repository import ClinicLocalRepository, ClinicRepository


def unique_url_name(locals_: ClinicLocalRepository, clinic_id: UUID, name: str, excluding_id: UUID | None = None) -> str:
    base = slugify(name)
    candidate = base
    suffix = 2
    while locals_.url_name_exists(clinic_id, candidate, excluding_id):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def create_clinic(clinics: ClinicRepository, name: str, brand_color: str) -> Clinic:
    clinic = Clinic.register(name, brand_color)
    clinics.add(clinic)
    return clinic


def list_clinics(clinics: ClinicRepository) -> list[Clinic]:
    return clinics.list()


def get_clinic(clinics: ClinicRepository, clinic_id: UUID) -> Clinic:
    return clinics.get(clinic_id)


def update_clinic(clinics: ClinicRepository, clinic_id: UUID, name: str | None, brand_color: str | None) -> Clinic:
    clinic = clinics.get(clinic_id)
    if name is not None:
        clinic.rename(name)
    if brand_color is not None:
        clinic.recolor(brand_color)
    clinics.save(clinic)
    return clinic


def delete_clinic(clinics: ClinicRepository, clinic_id: UUID) -> None:
    clinics.delete(clinic_id)


def add_local(clinics: ClinicRepository, locals_: ClinicLocalRepository, clinic_id: UUID, name: str, telephone: str, address: str | None = None) -> ClinicLocal:
    clinics.get(clinic_id)
    local = ClinicLocal.register(clinic_id, name, telephone, address)
    local.change_url_name(unique_url_name(locals_, clinic_id, local.name))
    locals_.add(local)
    return local


def list_locals(clinics: ClinicRepository, locals_: ClinicLocalRepository, clinic_id: UUID) -> list[ClinicLocal]:
    clinics.get(clinic_id)
    return locals_.list_for_clinic(clinic_id)


def get_local(locals_: ClinicLocalRepository, clinic_id: UUID, local_id: UUID) -> ClinicLocal:
    return locals_.get(clinic_id, local_id)


def update_local(locals_: ClinicLocalRepository, clinic_id: UUID, local_id: UUID, name: str | None, telephone: str | None, address: str | None = None) -> ClinicLocal:
    local = locals_.get(clinic_id, local_id)
    if name is not None:
        local.rename(name)
        local.change_url_name(unique_url_name(locals_, clinic_id, local.name, local.id))
    if telephone is not None:
        local.change_telephone(telephone)
    if address is not None:
        local.change_address(address)
    locals_.save(local)
    return local


def delete_local(locals_: ClinicLocalRepository, clinic_id: UUID, local_id: UUID) -> None:
    locals_.delete(clinic_id, local_id)
