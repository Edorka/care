# Implementation Plan: Clinic Registration

**Branch**: `002-clinic-registration` | **Date**: 2026-12-09 | **Spec**: specs/002-clinic-registration/spec.md
**Summary**: `User` entity with scrypt-hashed password and lifecycle timestamps, plus one atomic `POST /clinics/register` that creates clinic, first local and owner.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: existing FastAPI, SQLAlchemy 2, Alembic, pytest, httpx. No new dependency — `hashlib.scrypt`, `secrets`, `hmac`, `base64`, `datetime` are stdlib (constitution IV).  
**Storage**: SQLAlchemy + Alembic migration `0002` on top of `0001`; SQLite in-memory (tests), SQLite file (dev), PostgreSQL (prod). ORM models only in `infrastructure/`.  
**Testing**: pytest; schema built via `Base.metadata.create_all` for tests, migrations verified separately against a real sqlite file.  
**Constraints**: UUIDs stored as `String(36)`; UTC timestamps stored as timezone-naive ISO strings for dialect parity; no `Enum` column type — role stored as a code string.

## Constitution Check (GATE — before design)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | spec Privacy section inventories name/surname/email as personal data; no Art. 9 data; secrets excluded from responses/errors/logs; erasure rule defined |
| II. Hexagonal | PASS | `PasswordHasher` and `ClinicRegistrationRepository` ports in `application/`; scrypt + SQLAlchemy adapters in `infrastructure/`; domain imports stdlib only |
| III. i18n | PASS | backend and frontend message ids added to `en`/`es` catalogs; role stored as code, not localized text; structural errors stay code-only |
| IV. Brevity | PASS | no new dependency; four stdlib predicates instead of a validation library; confirmation kept in existing component state; single registration repository instead of a generic Unit of Work abstraction |
| V. SDD | PASS | spec approved before this plan |

## Project Structure

```text
backend/care/
  domain/          user.py (User entity, Role enum, validation, errors)
  application/     ports.py (PasswordHasher, ClinicRegistrationRepository),
                   registration_use_cases.py (register_clinic)
  infrastructure/
    persistence/   models.py (+UserModel, +mappers),
                   user_repository_sql.py (scrypt hasher),
                   clinic_registration_repository_sql.py (single-session staging + one commit),
                   database.py (unchanged)
    http/          app.py (+/clinics/register, +error handlers), schemas.py (+DTOs), i18n.py (+messages)
migrations/        versions/0002_clinic_registration.py

frontend/src/
  messages.js      (+password rule / confirmation ids in en/es)
  App.jsx          (+confirmation field, live rule list, disabled submit)
  styles.css       (+rule list states)

tests/
  unit/            test_user.py, test_password_hasher.py, test_registration_use_cases.py
  contract/        test_user_repository_contract.py
  integration/     test_clinic_registration_api.py
```

## Design Decisions

**Atomicity.** Existing repositories call `session.commit()` inside `add()`. Reusing them would commit three times and break rollback. Smallest fix: a dedicated `ClinicRegistrationRepository` port whose SQL adapter receives the same `Session` as the request, stages `ClinicModel`, `ClinicLocalModel` and `UserModel`, and commits exactly once. Existing `001` repositories and endpoints stay untouched. A `flush()` before commit surfaces duplicate-email `IntegrityError` inside the same transaction, translated to `EmailAlreadyExists`. No `UserRepository` port is added — nothing consumes it until user CRUD exists.

**Password.** `PasswordHasher.hash` returns `scrypt$<n>$<r>$<p>$<salt_b64>$<hash_b64>`; `verify` parses it and uses `hmac.compare_digest`. Parameters are embedded so future rehash needs no migration. Salt from `secrets.token_bytes(16)`. Port lives in `application/ports.py`; implementation in `infrastructure/persistence/user_repository_sql.py`.

**User entity.** `@dataclass` with `Role(StrEnum)`, `ensure_email` (strip + lower + single `@` check), `ensure_name` reused from `domain/clinic.py`, and `ensure_password`. `register` sets `created_at = password_updated_at = datetime.now(timezone.utc)`. `deactivate()` / `reactivate()` mutate `deactivated_at`. `is_active` is a property. `password_updated_at >= created_at` holds because both are set together and no change-password path exists.

**Password policy.** `ensure_password` rejects a value unless it is at least 12 characters and contains an uppercase character, a digit, and a character that is neither alphanumeric nor whitespace. Python's `str.isupper()`, `isdigit()`, `isalnum()`, `isspace()` are Unicode-aware, so `Á`/`Ñ` count as uppercase and `ñ` is not mistaken for a symbol. Four short predicates, no regex, no comments. `invalid_password` in both catalogs lists all four requirements in one message.

**Confirmation.** Frontend-only. `password_confirmation` lives in component state, is compared in the browser, and is never included in the request body — sending it would duplicate a secret over the wire (principle I, data minimization). The submit button is disabled while any requirement is unmet or the values differ; the unmet requirements are rendered under the password field with `aria-describedby` and `aria-live="polite"`, and a mismatch message appears under the confirmation field. Every string is catalogued in en/es. The Python rule is the authority; the JS feedback is presentation only and may differ slightly on exotic Unicode characters, in which case the backend still rejects the request.

**Domain errors** `InvalidEmail`, `EmptyName` (from `domain/clinic.py`), `InvalidPassword`, `EmailAlreadyExists` map through the existing `ERROR_MESSAGE_IDS` handler loop.

**DTOs.** `ClinicRegister` nests `clinic: ClinicCreate`, `local: LocalCreate`, `owner: OwnerCreate` (name, surname, email, password). `RegistrationOut` returns `clinic_id`, `local_id`, `owner_id` only — no secret fields by construction.

**Role exposure.** `owner` is fixed by the use case, not taken from the request. `admin`/`worker` exist in the enum for later features; no endpoint assigns them yet.

## Privacy Controls Design

Response schema has no password fields; request password is never echoed in errors (structural handler returns loc/type only); no logging statement accepts user fields. Duplicate-email error carries a stable id, not the address. Hash is one-way with per-user salt.

## i18n Points

Backend ids in both catalogs: `invalid_email`, `invalid_password`, `email_already_exists`. Blank person names reuse the existing `empty_name` id via `ensure_name` from `domain/clinic.py`. Frontend ids in both catalogs: `field.password_confirmation`, `password.rule.length`, `password.rule.uppercase`, `password.rule.digit`, `password.rule.symbol`, `password.mismatch`, `password.requirements.label`. `Accept-Language` resolution unchanged.

## Complexity Tracking

| Addition | Justification | Rejected alternative |
|---|---|---|
| `ClinicRegistrationRepository` port + adapter | Required for FR-012 atomicity given existing repos commit internally | Generic Unit of Work abstraction (speculative, touches all 001 repos) |
| `PasswordHasher` port | Hexagonal seam for the deferred auth feature | Hashing inline in the adapter (would need refactor at login) |
| `password_updated_at` | Requested; forward-compatible rotation | Rotation enforcement now (no login exists) |
| Frontend rule list | FR-015/FR-016 require live, accessible feedback | Native `title`/`pattern` (not translated, not live, not accessible) |

## Constitution Check (re-check after design)

All five principles still PASS. Layer direction holds: `domain/user.py` imports only stdlib; `application/` imports domain + `typing`; `infrastructure/` imports both. No hardcoded user-facing strings. No new dependencies. Spec approved before design; tasks derived from it.
