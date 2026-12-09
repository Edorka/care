import pytest

from care.infrastructure.persistence.user_repository_sql import ScryptPasswordHasher


@pytest.fixture
def hasher():
    return ScryptPasswordHasher()


def test_verify_succeeds_for_the_original_password(hasher):
    encoded = hasher.hash("ValidPass12!")
    assert hasher.verify("ValidPass12!", encoded)


def test_verify_rejects_a_different_password(hasher):
    encoded = hasher.hash("ValidPass12!")
    assert not hasher.verify("wronghorse", encoded)


def test_each_hash_uses_a_different_salt(hasher):
    assert hasher.hash("ValidPass12!") != hasher.hash("ValidPass12!")


def test_encoded_value_embeds_algorithm_and_parameters(hasher):
    assert hasher.hash("ValidPass12!").startswith("scrypt$16384$8$1$")


def test_verify_rejects_a_corrupted_encoded_value(hasher):
    assert not hasher.verify("ValidPass12!", "not-a-valid-hash")
