# Feature Specification: Clinic Registration

**Feature Branch**: `002-clinic-registration`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: User model (name, surname, clinic, role, email, hashed password, activation) with an atomic registration endpoint that creates the clinic, its first local and the owner.

## User Stories

### User Story 1 – Register a clinic with its owner (Priority: P1)

A back-office operator submits clinic data, its first local data and the owner's account data in one request; the system creates all three atomically.

**Why this priority**: the existing `POST /clinics` leaves ownerless clinics; the first patient-data feature needs a clinic with an accountable owner.

**Independent Test**: `POST /clinics/register` returns ids for clinic, local and owner; a failed registration leaves no rows.

**Acceptance Scenarios**:

1. **Given** no clinics, **When** registration is submitted with clinic, first local and owner data, **Then** a 201 returns ids for all three.
2. **Given** that response, **Then** it contains neither `password` nor `password_hash`, and the owner has `role=owner`, `creator_id=null`, `is_active=true`, `password_updated_at == created_at`.
3. **Given** a duplicate email, **When** registration is submitted, **Then** a translated 409 with a stable `message_id` is returned and no clinic, local or user row exists.
4. **Given** a plaintext password, **Then** the stored value is a scrypt-encoded string and verification succeeds only for that password.
5. **Given** an owner, **When** deactivated then reactivated, **Then** `is_active` goes false then true.
6. **Given** a semantic error with `Accept-Language: es`, **Then** the message resolves from the `es` catalog.
7. **Given** a fresh environment, **When** `alembic upgrade head` runs, **Then** `users` exists with a unique email index and both foreign keys.
8. **Given** a password missing any complexity rule or a mismatched confirmation, **Then** the submit button is disabled, the unmet rules are listed under the password field, and nothing is sent to the API.

---

### User Story 2 – Store account lifecycle metadata (Priority: P1)

The user record carries activation and password-rotation timestamps for the future authentication feature.

**Why this priority**: enforcement is deferred, but the columns must exist now to avoid a second migration.

**Independent Test**: domain unit tests for `is_active`, `deactivate`, `reactivate` and the timestamp invariant.

**Acceptance Scenarios**:

1. **Given** a registered owner, **Then** `created_at`, `password_updated_at` are UTC and equal, `deactivated_at` is null, `creator_id` is null.
2. **Given** any user, **Then** `password_updated_at >= created_at`.

## Edge Cases

- Duplicate email is rejected before any row is written.
- Blank name/surname, malformed email, a password failing any complexity rule, and unknown role are rejected with translated 422s.
- A password-confirmation mismatch blocks the request in the browser; the backend never receives the confirmation value.
- `creator_id` self-reference is nullable; the bootstrap owner has none.
- `POST /clinics` remains available and still creates ownerless clinics (legacy path).

## Requirements

### Functional Requirements

- **FR-001**: System MUST expose `POST /clinics/register` that atomically creates one clinic, one local and one owner user.
- **FR-002**: System MUST store `password_hash` using stdlib `hashlib.scrypt` with a per-user random salt, encoded with its parameters, verified in constant time.
- **FR-003**: System MUST keep a `PasswordHasher` port in `application/` implemented in `infrastructure/`.
- **FR-004**: `email` MUST be globally unique, trimmed and lowercased on write.
- **FR-005**: `role` MUST be one of `owner`, `admin`, `worker`, stored as a code with no roles table. The registration endpoint assigns `owner`; no endpoint assigns the other roles yet.
- **FR-006**: `clinic_id` MUST be a required foreign key to `clinics`; single clinic per user.
- **FR-007**: `deactivated_at` (nullable timestamp) MUST replace the `active` boolean; `is_active` is derived; `deactivate()` sets it and `reactivate()` clears it.
- **FR-008**: `password_updated_at` MUST equal `created_at` at registration and be non-null; rotation enforcement is out of scope but the future auth feature MUST compare it against the rotation window.
- **FR-009**: The future authentication feature MUST refuse login and actions when `is_active` is false; enforcement is out of scope here.
- **FR-010**: Responses and errors MUST NOT contain `password`, `password_hash` or email values.
- **FR-011**: Semantic errors MUST be translated per `Accept-Language` (en/es) with stable `message_id`.
- **FR-012**: All three inserts MUST share one transaction; any failure rolls back all of them.
- **FR-013**: A fresh environment MUST reach the new schema from one migration command.
- **FR-014**: `password` MUST be at least 12 characters and contain an uppercase letter, a digit and a symbol (a character that is neither alphanumeric nor whitespace). Uppercase detection MUST be Unicode-aware so `Á`/`Ñ` count.
- **FR-015**: The registration UI MUST provide a password-confirmation field, show which complexity requirements are still unmet as the user types, show a mismatch message under the confirmation field, and disable submission until the password is valid and both values match. The confirmation value MUST NOT be sent to the API.
- **FR-016**: Password-requirement feedback MUST be exposed accessibly (`aria-describedby`, `aria-live`) and MUST not rely on colour alone.

### Key Entities

- **User**: id, name, surname, clinic_id, role, email, password_hash, created_at, password_updated_at, deactivated_at, creator_id (nullable self-FK). `is_active` derived.
- **Clinic**, **ClinicLocal**: unchanged from feature 001.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| name, surname | ID (personal data, Art. 4(1)) | Identify the accountable account holder of a clinic. |
| email | contact | Account identifier and future authentication credential. |
| password_hash | credential (derived secret) | Authenticate the account holder; never stored in plaintext. |
| created_at, password_updated_at, deactivated_at | metadata | Account lifecycle and future rotation checks. |
| creator_id | ID reference | Audit which account created another; null for the bootstrap owner. |

No special-category health data (Art. 9) is processed by this feature.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b) contract performance for staff accounts; Art. 9 is not triggered. Lawful basis for the first patient-data feature is reviewed there.
- **Retention**: kept while the account is needed for the clinic; hard delete on erasure for now. Anonymization is revisited when clinical audit records reference users.
- **Access & audit**: account data is not clinical data, so no clinical audit events are emitted. Account creation/deactivation is not logged with personal fields; logs emit ids only if any.
- **Erasure / portability impact**: Art. 17 request deletes the user row; `creator_id` on surviving rows is set to null (nullable FK). Art. 20 export is out of scope, deferred to the account-management feature.
- **Cross-feature exposure**: no patient data exists in this feature; no email, name, surname or password reaches logs, errors, URLs or analytics. Response schemas exclude all secret fields.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: A single registration request creates exactly one clinic, one local and one owner; a duplicate-email failure creates zero rows.
- **SC-002**: No response or error payload contains `password`, `password_hash` or an email value.
- **SC-003**: `verify` returns true for the registered password and false for any other value.
- **SC-004**: Semantic errors resolve in en/es with a stable `message_id`.
- **SC-005**: `alembic upgrade head` on a fresh database produces `users` with a unique email index, `clinic_id` FK and nullable `creator_id` self-FK.
- **SC-006**: A password missing any of the four complexity rules is rejected by the API with `invalid_password`, and the UI disables submission and names the unmet rules.
- **SC-007**: The frontend request body contains only `clinic`, `owner` and `local`, with a single `owner.password`; no confirmation field is constructed or transmitted.

## Assumptions

- `nane` in the request means `name`.
- `active (true|false)` is superseded by `deactivated_at`; `is_active` is derived.
- The first user is the `owner` and is created with the clinic and its first local; no seeded system user exists.
- `POST /clinics` is kept unchanged; ownerless clinics are a documented legacy path to retire in a later feature.
- Password strength is 12+ characters with uppercase, digit and symbol; confirmation is a UI-only concern and is never transmitted.
- Login, authorization, `is_active` enforcement, `change_password`, rotation enforcement, general user CRUD, workers, multi-clinic, a roles table and audit events are out of scope.
- Request-shape validation errors return machine-readable codes without authored free text, as in feature 001.
