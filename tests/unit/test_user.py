from datetime import datetime, timezone
from uuid import uuid4

import pytest

from care.domain.clinic import EmptyName
from care.domain.user import InvalidEmail, InvalidPassword, Role, User, ensure_email, ensure_password

VALID_PASSWORD = "ValidPass12!"


def owner(**overrides):
    fields = dict(
        name="  Ana  ",
        surname=" García ",
        clinic_id=uuid4(),
        email="  ANA@Example.COM ",
        password_hash="scrypt$1$2$3$c2FsdA$aGFzaA",
    )
    return User.register(**{**fields, **overrides})


def test_registration_normalizes_and_sets_owner_defaults():
    user = owner()
    assert user.name == "Ana"
    assert user.surname == "García"
    assert user.email == "ana@example.com"
    assert user.role == Role.OWNER
    assert user.creator_id is None
    assert user.is_active
    assert user.deactivated_at is None
    assert user.created_at == user.password_updated_at
    assert user.created_at.tzinfo == timezone.utc


@pytest.mark.parametrize("email", ["", "no-at", "a@b", "a @b.com", "a@b .com"])
def test_invalid_email_is_rejected(email):
    with pytest.raises(InvalidEmail):
        ensure_email(email)


def test_valid_password_is_accepted():
    assert ensure_password(VALID_PASSWORD) == VALID_PASSWORD


@pytest.mark.parametrize(
    "password",
    [
        "ValidPas12!",
        "validpass12!",
        "ValidPasss!x",
        "ValidPass12x",
    ],
)
def test_password_failing_any_rule_is_rejected(password):
    with pytest.raises(InvalidPassword):
        ensure_password(password)


def test_unicode_uppercase_counts():
    assert ensure_password("ÁlvaroPass1!")


@pytest.mark.parametrize("field", ["name", "surname"])
def test_blank_person_name_is_rejected(field):
    with pytest.raises(EmptyName):
        owner(**{field: "   "})


def test_deactivation_is_reversible():
    user = owner()
    user.deactivate()
    assert not user.is_active
    assert isinstance(user.deactivated_at, datetime)
    user.reactivate()
    assert user.is_active
    assert user.deactivated_at is None


def test_password_updated_at_never_precedes_created_at():
    user = owner()
    assert user.password_updated_at >= user.created_at
