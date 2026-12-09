import pytest

from care.application.registration_use_cases import register_clinic
from care.domain.clinic import EmptyName, InvalidBrandColor, InvalidTelephone
from care.domain.user import InvalidEmail, InvalidPassword, Role


class FakeHasher:
    def hash(self, plain: str) -> str:
        return f"hashed:{plain}"

    def verify(self, plain: str, encoded: str) -> bool:
        return encoded == self.hash(plain)


class FakeRegistrations:
    def __init__(self) -> None:
        self.calls = []

    def add(self, clinic, local, owner) -> None:
        self.calls.append((clinic, local, owner))


def register(registrations, **overrides):
    fields = dict(
        registrations=registrations,
        hasher=FakeHasher(),
        name="Sonrisas",
        brand_color="#0F8B8D",
        local_name="Centro",
        telephone="+34910000000",
        owner_name="Ana",
        owner_surname="García",
        email="ana@example.com",
        password="ValidPass12!",
    )
    return register_clinic(**{**fields, **overrides})


def test_registration_stages_clinic_local_and_owner_once():
    registrations = FakeRegistrations()
    result = register(registrations)
    assert registrations.calls == [(result.clinic, result.local, result.owner)]
    assert result.clinic.name == "Sonrisas"
    assert result.clinic.brand_color == "#0f8b8d"
    assert result.local.clinic_id == result.clinic.id
    assert result.owner.clinic_id == result.clinic.id
    assert result.owner.role == Role.OWNER


def test_password_is_hashed_before_storage():
    result = register(FakeRegistrations())
    assert result.owner.password_hash == "hashed:ValidPass12!"


def test_owner_email_is_normalized():
    result = register(FakeRegistrations(), email="  ANA@Example.COM ")
    assert result.owner.email == "ana@example.com"


@pytest.mark.parametrize(
    "overrides,error",
    [
        ({"name": "  "}, EmptyName),
        ({"brand_color": "red"}, InvalidBrandColor),
        ({"telephone": "12"}, InvalidTelephone),
        ({"owner_name": " "}, EmptyName),
        ({"owner_surname": ""}, EmptyName),
        ({"email": "nope"}, InvalidEmail),
        ({"password": "validpass12!"}, InvalidPassword),
    ],
)
def test_invalid_input_never_reaches_repository(overrides, error):
    registrations = FakeRegistrations()
    with pytest.raises(error):
        register(registrations, **overrides)
    assert registrations.calls == []
