import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from care.infrastructure.persistence.models import UsedRefreshTokenModel, UserModel, timestamp_to_string, user_to_domain

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SALT_LENGTH = 16


def encode(plain: str, salt: bytes) -> str:
    derived = hashlib.scrypt(plain.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${base64.b64encode(salt).decode()}${base64.b64encode(derived).decode()}"


def decode(encoded: str) -> tuple[int, int, int, bytes, bytes]:
    algorithm, n, r, p, salt, derived = encoded.split("$")
    if algorithm != "scrypt":
        raise ValueError("unsupported hash algorithm")
    return int(n), int(r), int(p), base64.b64decode(salt), base64.b64decode(derived)


class ScryptPasswordHasher:
    def hash(self, plain: str) -> str:
        return encode(plain, secrets.token_bytes(SALT_LENGTH))

    def verify(self, plain: str, encoded: str) -> bool:
        try:
            n, r, p, salt, expected = decode(encoded)
        except (ValueError, TypeError):
            return False
        actual = hashlib.scrypt(plain.encode(), salt=salt, n=n, r=r, p=p)
        return hmac.compare_digest(actual, expected)


class SqlRefreshTokenDenylist:
    def __init__(self, session: Session) -> None:
        self.session = session

    def consume(self, jti: str, expires_at: datetime) -> bool:
        now = timestamp_to_string(datetime.now(timezone.utc))
        self.session.execute(delete(UsedRefreshTokenModel).where(UsedRefreshTokenModel.expires_at < now))
        self.session.add(UsedRefreshTokenModel(jti=jti, expires_at=timestamp_to_string(expires_at)))
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            return False
        return True


class SqlUserLookup:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_email(self, email: str):
        model = self.session.scalar(select(UserModel).where(UserModel.email == email))
        return None if model is None else user_to_domain(model)

    def get_by_id(self, user_id):
        model = self.session.get(UserModel, str(user_id))
        return None if model is None else user_to_domain(model)
