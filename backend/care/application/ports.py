from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from care.domain.clinic import Clinic, ClinicLocal
from care.domain.user import Role, User


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    clinic_id: UUID
    role: Role

    @classmethod
    def from_user(cls, user: User) -> "Principal":
        return cls(user_id=user.id, clinic_id=user.clinic_id, role=user.role)


class PasswordHasher(Protocol):
    def hash(self, plain: str) -> str: ...
    def verify(self, plain: str, encoded: str) -> bool: ...


class ClinicRegistrationRepository(Protocol):
    def add(self, clinic: Clinic, local: ClinicLocal, owner: User) -> None: ...


class UserLookup(Protocol):
    def get_by_email(self, email: str) -> User | None: ...


class TokenService(Protocol):
    def issue(self, principal: Principal, kind: str) -> str: ...
    def verify(self, token: str, kind: str) -> Principal: ...
