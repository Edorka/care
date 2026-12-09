# Implementation Plan: Login and JWT Authorization

**Branch**: `004-login-jwt` | **Date**: 2026-12-09 | **Spec**: specs/004-login-jwt/spec.md
**Summary**: `POST /login` and `POST /refresh` issue PyJWT tokens; a global dependency protects all endpoints except those two and `/clinics/register`; an `only_owner` dependency gates mutations by role and clinic; locals gain a nullable address; the frontend splits into login `/` and register `/register` views.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: existing FastAPI, SQLAlchemy 2, Alembic, pytest, httpx, React/Parcel. **New: `PyJWT`** — hand-rolling HS256 signing/verification in a system that will hold health data is the one place not to be lazy; PyJWT handles algorithm confusion, expiry and constant-time verification. Justification required by constitution IV and recorded here. No other new dependency; no router library.  
**Storage**: SQLAlchemy + Alembic migration `0003` adding `clinic_locals.address`; SQLite in-memory (tests), SQLite file (dev), PostgreSQL (prod). ORM models only in `infrastructure/`. No new tables — refresh tokens are self-contained JWTs.  
**Testing**: pytest; schema built via `Base.metadata.create_all` for tests, migration verified against a real sqlite file.  
**Constraints**: UUIDs stored as `String(36)`; UTC timestamps as ISO strings; role stored as a code string; `CARE_JWT_SECRET` required in every environment and read at import time so startup fails fast.

## Constitution Check (GATE — before design)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | spec Privacy section inventories login email, credential, UUID claims, address; no Art. 9 data; tokens carry no email; errors carry stable ids only; retention = token TTL; erasure shortcut documented |
| II. Hexagonal | PASS | `UserLookup`, `TokenService` ports in `application/`; PyJWT adapter in `infrastructure/auth/`, SQL lookup in `infrastructure/persistence/`; domain imports stdlib only; HTTP layer owns all auth dependencies |
| III. i18n | PASS | 4 new backend ids and all new frontend text added to en/es catalogs; no authored strings in code; no new locale needs code changes |
| IV. Brevity | PASS | one new dependency, justified above; `only_owner` is a dependency not a signature-hiding decorator; no denylist, no token table, no refresh rotation, no router, no UoW |
| V. SDD | PASS | spec approved before this plan; tasks derived from it |

## Project Structure

```text
backend/care/
  domain/
    user.py                 (+InvalidCredentials, +InvalidToken, +Forbidden)
    clinic.py               (ClinicLocal.address, ensure_address, change_address)
  application/
    ports.py                (+UserLookup, +TokenService)
    login_use_cases.py      (login, refresh)
    clinic_use_cases.py     (address argument on add_local / update_local)
  infrastructure/
    auth/jwt.py             (PyJwtTokenService, jwt_settings_from_env, Principal)
    persistence/
      models.py             (address column + mappers)
      user_repository_sql.py (+SqlUserLookup)
      clinic_repository_sql.py (+address in save)
      clinic_registration_repository_sql.py (+address passed through)
    http/
      app.py                (global auth, 2 routes, only_owner, error mappings)
      schemas.py            (+LoginIn, +RefreshIn, +TokenOut, address on local DTOs)
      i18n.py               (+4 ids in en/es)
migrations/versions/
  0003_local_address.py

frontend/
  index.html                (single entry)
  src/
    index.jsx               (select Login or Register by window.location.pathname)
    App.jsx                 (shared shell: locale, header, notice, Field, status)
    Login.jsx               (form, /login, token storage, refresh on reload)
    Register.jsx            (existing form + address + link back)
    messages.js             (+new ids in en/es)
    styles.css              (+link styling)
  package.json              (+second build entry)

tests/
  conftest.py               (CARE_JWT_SECRET, auth fixtures)
  unit/                     test_login_use_cases.py, test_jwt.py
  integration/              test_login_api.py, +address and 403 cases in existing suites
  contract/                 test_user_repository_contract.py (+lookup cases)
```

## Design Decisions

**Token shape.** HS256 via PyJWT. Access TTL 1800s, refresh TTL 604800s, both constants in `infrastructure/auth/jwt.py`. Claims `sub` (user UUID string), `clinic_id` (UUID string), `role` (code string), `iat`, `exp`, `typ`, `jti` (a random UUID so two tokens issued within the same second are distinct). `jwt.decode` is called with `algorithms=["HS256"]` explicitly so an `alg: none` or RS/HS confusion token cannot pass. `PyJwtTokenService.verify` returns a `Principal` dataclass and raises `InvalidToken` for any `InvalidTokenError` from PyJWT; it also rejects a `typ` that does not match the expected one.

**Secret.** `jwt_settings_from_env()` reads `CARE_JWT_SECRET`, raises `RuntimeError` when unset or blank, and is called in `app.py` at module import — matching `allowed_origin_from_env`'s fail-fast behaviour. `build_app` receives `tokens: TokenService` explicitly so `tests/conftest.py` can supply a service built with a test key without mutating process env at import time. No default key is shipped.

**Ports.** `UserLookup.get_by_email(email) -> User | None` and `TokenService.issue(user, kind) -> str` / `verify(token, kind) -> Principal` live in `application/ports.py`. `Principal` is an application DTO, not a framework type, so inner layers never import PyJWT or FastAPI.

**Use cases.** `login(lookup, hasher, tokens, email, password)` normalizes with `ensure_email`, loads the user, verifies the hash and `is_active`, then issues both tokens. Every failure raises the same `InvalidCredentials` — including a malformed email, so `ensure_email`'s `InvalidEmail` is caught and re-raised as `InvalidCredentials`. `refresh(tokens, refresh_token)` verifies with `kind="refresh"` and re-issues. Both functions are short with early returns; no password value leaves the request.

**User lookup.** `SqlUserLookup` in the existing `user_repository_sql.py` runs `select(UserModel).where(UserModel.email == normalized_email)` and maps through `user_to_domain`. Read-only, no commit, so it cannot disturb the registration repository's single-commit transaction.

**Global auth.** A `FastAPI(dependencies=[Depends(authenticated_principal)])` on `build_app` protects every route by default; the three public routes are registered on a second `FastAPI` app mounted without that dependency, or the dependency is applied per-route. Smallest working form: keep one `FastAPI` instance and add `principal: Principal = Depends(authenticated_principal)` as a parameter to each protected route via a shared `Depends` object assigned once (`authenticated = Depends(authenticated_principal)`), then `principal: Principal = authenticated` on the 11 protected routes. Reads get the plain dependency; the 8 mutations additionally depend on `only_owner`. This avoids a mount (which would change route paths) and keeps the OpenAPI schema correct.

**`only_owner`.** Named to match the request, implemented as a FastAPI dependency, not a Python decorator. A `@functools.wraps` decorator hides the route's real signature from FastAPI and breaks `Depends` injection; signature surgery is more code and brittle. `only_owner(request: Request, principal: Principal = authenticated)` reads `request.path_params["clinic_id"]` — declaring `clinic_id` as a dependency parameter would make FastAPI treat it as a query parameter and never inject the path value. It raises `Forbidden` when `principal.role != Role.OWNER` or when the path `clinic_id` is present and differs from `principal.clinic_id`. `POST /clinics` has no path parameter, so only the role is checked.

**Error handling.** `InvalidCredentials` → 401 `invalid_credentials`, `InvalidToken` → 401 `invalid_token`, `Forbidden` → 403 `forbidden`, missing/malformed `Authorization` header → 401 `unauthorized`. All go through the existing `ERROR_MESSAGE_IDS` loop and `localized_error`, so `Accept-Language` still works. The `HTTPBearer` helper is not used, to keep the header parsing in one small function that returns `unauthorized` uniformly.

**Address.** `ClinicLocal.address: str | None`. `ensure_address` strips, returns `None` for blank, and enforces `len <= 200` via `InvalidAddress`. `register` and `change_address` use it. `LocalCreate.address` / `LocalUpdate.address` are `str | None = None` with `Field(max_length=200)`; `LocalOut.address: str | None`. Mappers carry the field; `SqlClinicLocalRepository.save` assigns it. Migration `0003` uses `op.add_column` with `nullable=True`, `sa.String(200)`, and `downgrade` drops it. No backfill — existing rows keep `NULL`.

**Frontend split.** One Parcel HTML entry; `index.jsx` picks `Login` or `Register` by `window.location.pathname` (trailing slashes trimmed). Parcel's dev server already serves `index.html` for unknown paths, so `/register` resolves without a second entry or a router. A single entry also avoids the failure mode where a stale dev server started with only `index.html` silently falls back to the login view for `/register`. `App.jsx` is a shared shell exporting `Field`, `use_locale`, `Shell`, `Status`, `Link`; `Login.jsx` and `Register.jsx` hold their own form state and submit functions. `process.env.CARE_API_URL` is a base URL (default `http://localhost:8000`) with `/login`, `/refresh`, `/clinics/register` appended. Access token in a module-level variable, refresh token in `localStorage` under `care.refresh_token`; on mount, if a refresh token exists, `POST /refresh` is attempted and failure clears the stored token. Plain `<a href="/register">` / `<a href="/">` links with catalogued labels.

**Test fixtures.** `tests/conftest.py` sets `CARE_JWT_SECRET` before importing `app`, builds a `PyJwtTokenService` with that key, and exposes `auth_headers(client)` which registers a clinic and logs in. An `auth_client` fixture wraps `client` with default `Authorization` headers so existing `test_clinic_api.py` and `test_clinic_registration_api.py` bodies need only the address field added; the public `/clinics/register` tests keep using the unauthenticated `client`.

## Privacy Controls Design

No email, password, hash or token is logged or echoed. `TokenOut` contains tokens only by design; `LoginIn` is never reflected in errors because the structural handler strips values. Token `sub` is a UUID, so a captured token does not disclose contact data. `invalid_credentials` covers unknown email, wrong password, malformed email and deactivated account identically, preventing account enumeration. Tokens are header-borne, never in URLs. Production requires HTTPS via the existing CORS/origin rules. `shortcut:` no revocation on deactivation, erasure or password change — issued tokens remain valid until expiry; upgrade to a per-request `UserLookup` check or a denylist when clinical data is introduced.

## i18n Points

Backend ids in both catalogs: `invalid_credentials`, `unauthorized`, `invalid_token`, `forbidden`, `invalid_address`. Frontend ids in both catalogs: `app.title.login`, `app.title.register`, `action.login`, `link.to_register`, `link.to_login`, `field.email`, `field.password` (reuse), `field.address`, `status.login_success`, `status.login_error`, `status.session_restored`, `status.refresh_failed`. All visible text resolves through `t(locale, key)`; locale selection and persistence unchanged from feature 003.

## Complexity Tracking

| Addition | Justification | Rejected alternative |
|---|---|---|
| `PyJWT` dependency | Correct HS256 handling, expiry and algorithm pinning for a system that will hold health data | ~20 lines of stdlib `hmac`/`base64`/`json` signing (self-rolled crypto, easy to get wrong) |
| `POST /refresh` + refresh token | Access tokens are 30 min by requirement, so a session needs a renewal path | Long-lived access tokens (would violate the 30-minute requirement) |
| `only_owner` as a dependency | Preserves FastAPI signature introspection and `Depends` injection | A `@only_owner` decorator (hides the signature; needs fragile `__signature__` surgery) |
| Pathname switch in `index.jsx` | One entry, no router, `/register` resolved by Parcel's existing index fallback | Two Parcel HTML entries (a stale dev server silently serves the wrong view) or `react-router` (extra dependency) |

## Constitution Check (re-check after design)

All five principles still PASS. Layer direction holds: `domain/user.py` and `domain/clinic.py` import only stdlib; `application/` imports domain + `typing`/`dataclasses`; `infrastructure/` imports both plus PyJWT and FastAPI. No hardcoded user-facing strings; all new ids are in en and es. One new dependency, justified above. Spec approved before design; tasks derived from it. Small function bodies throughout: each new function does one thing with early returns.
