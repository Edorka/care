from dataclasses import dataclass

from care.application.ports import ClinicRegistrationRepository, PasswordHasher
from care.domain.clinic import Clinic, ClinicLocal
from care.domain.user import User, ensure_password


@dataclass
class RegistrationResult:
    clinic: Clinic
    local: ClinicLocal
    owner: User


def register_clinic(
    registrations: ClinicRegistrationRepository,
    hasher: PasswordHasher,
    name: str,
    brand_color: str,
    local_name: str,
    telephone: str,
    owner_name: str,
    owner_surname: str,
    email: str,
    password: str,
    address: str | None = None,
) -> RegistrationResult:
    clinic = Clinic.register(name, brand_color)
    local = ClinicLocal.register(clinic.id, local_name, telephone, address)
    owner = User.register(owner_name, owner_surname, clinic.id, email, hasher.hash(ensure_password(password)))
    registrations.add(clinic, local, owner)
    return RegistrationResult(clinic=clinic, local=local, owner=owner)
