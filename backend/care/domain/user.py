import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from care.domain.clinic import ensure_name


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    WORKER = "worker"


class InvalidEmail(ValueError):
    pass


class InvalidPassword(ValueError):
    pass


class EmailAlreadyExists(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class InvalidToken(Exception):
    pass


class Forbidden(Exception):
    pass


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 12


def ensure_email(value: str) -> str:
    email = value.strip().lower()
    if not EMAIL_PATTERN.match(email):
        raise InvalidEmail()
    return email


def has_uppercase(value: str) -> bool:
    return any(character.isupper() for character in value)


def has_digit(value: str) -> bool:
    return any(character.isdigit() for character in value)


def has_symbol(value: str) -> bool:
    return any(not character.isalnum() and not character.isspace() for character in value)


def ensure_password(value: str) -> str:
    if len(value) < MIN_PASSWORD_LENGTH or not has_uppercase(value) or not has_digit(value) or not has_symbol(value):
        raise InvalidPassword()
    return value


@dataclass
class User:
    id: UUID
    name: str
    surname: str
    clinic_id: UUID
    role: Role
    email: str
    password_hash: str
    created_at: datetime
    password_updated_at: datetime
    deactivated_at: datetime | None
    creator_id: UUID | None

    @classmethod
    def register(cls, name: str, surname: str, clinic_id: UUID, email: str, password_hash: str) -> "User":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid4(),
            name=ensure_name(name),
            surname=ensure_name(surname),
            clinic_id=clinic_id,
            role=Role.OWNER,
            email=ensure_email(email),
            password_hash=password_hash,
            created_at=now,
            password_updated_at=now,
            deactivated_at=None,
            creator_id=None,
        )

    @property
    def is_active(self) -> bool:
        return self.deactivated_at is None

    def deactivate(self) -> None:
        self.deactivated_at = datetime.now(timezone.utc)

    def reactivate(self) -> None:
        self.deactivated_at = None
