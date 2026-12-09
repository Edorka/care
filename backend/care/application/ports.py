from typing import Protocol

from care.domain.clinic import Clinic, ClinicLocal
from care.domain.user import User


class PasswordHasher(Protocol):
    def hash(self, plain: str) -> str: ...
    def verify(self, plain: str, encoded: str) -> bool: ...


class ClinicRegistrationRepository(Protocol):
    def add(self, clinic: Clinic, local: ClinicLocal, owner: User) -> None: ...
