from dataclasses import dataclass

from care.application.ports import PasswordHasher, Principal, TokenService, UserLookup
from care.domain.user import InvalidCredentials, InvalidEmail, User, ensure_email

ACCESS_TOKEN_SECONDS = 1800


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int


def issue_pair(tokens: TokenService, principal: Principal) -> TokenPair:
    return TokenPair(
        access_token=tokens.issue(principal, "access"),
        refresh_token=tokens.issue(principal, "refresh"),
        token_type="bearer",
        expires_in=ACCESS_TOKEN_SECONDS,
    )


def find_active_user(users: UserLookup, hasher: PasswordHasher, email: str, password: str) -> User:
    try:
        normalized = ensure_email(email)
    except InvalidEmail:
        raise InvalidCredentials() from None
    user = users.get_by_email(normalized)
    if user is None or not user.is_active or not hasher.verify(password, user.password_hash):
        raise InvalidCredentials()
    return user


def login(users: UserLookup, hasher: PasswordHasher, tokens: TokenService, email: str, password: str) -> TokenPair:
    return issue_pair(tokens, Principal.from_user(find_active_user(users, hasher, email, password)))


def refresh(tokens: TokenService, refresh_token: str) -> TokenPair:
    return issue_pair(tokens, tokens.verify(refresh_token, "refresh"))
