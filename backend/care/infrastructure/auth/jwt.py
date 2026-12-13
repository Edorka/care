import os
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from care.application.ports import Principal
from care.domain.user import InvalidToken, Role

ALGORITHM = "HS256"
ACCESS_TOKEN_SECONDS = 1800
REFRESH_TOKEN_SECONDS = 7 * 24 * 3600
TOKEN_SECONDS = {"access": ACCESS_TOKEN_SECONDS, "refresh": REFRESH_TOKEN_SECONDS}


def jwt_secret_from_env() -> str:
    secret = os.environ.get("CARE_JWT_SECRET", "").strip()
    if not secret:
        raise RuntimeError("CARE_JWT_SECRET must be set to a non-empty signing key")
    return secret


class PyJwtTokenService:
    def __init__(self, secret: str) -> None:
        self.secret = secret

    def issue(self, principal: Principal, kind: str) -> str:
        now = datetime.now(timezone.utc)
        claims = {
            "sub": str(principal.user_id),
            "clinic_id": str(principal.clinic_id),
            "role": principal.role.value,
            "typ": kind,
            "jti": str(uuid4()),
            "iat": now,
            "exp": now + timedelta(seconds=TOKEN_SECONDS[kind]),
        }
        return jwt.encode(claims, self.secret, algorithm=ALGORITHM)

    def refresh_jti(self, token: str) -> tuple[str, datetime] | None:
        try:
            claims = jwt.decode(token, self.secret, algorithms=[ALGORITHM])
        except jwt.InvalidTokenError:
            raise InvalidToken() from None
        if claims.get("typ") != "refresh":
            raise InvalidToken()
        jti, exp = claims.get("jti"), claims.get("exp")
        if not jti or exp is None:
            return None
        return jti, datetime.fromtimestamp(exp, timezone.utc)

    def verify(self, token: str, kind: str) -> Principal:
        try:
            claims = jwt.decode(token, self.secret, algorithms=[ALGORITHM])
        except jwt.InvalidTokenError:
            raise InvalidToken() from None
        if claims.get("typ") != kind:
            raise InvalidToken()
        try:
            return Principal(
                user_id=UUID(claims["sub"]),
                clinic_id=UUID(claims["clinic_id"]),
                role=Role(claims["role"]),
            )
        except (KeyError, ValueError, TypeError, AttributeError):
            raise InvalidToken() from None
