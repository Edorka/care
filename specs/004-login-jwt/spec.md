# Feature Specification: Login and JWT Authorization

**Feature Branch**: `004-login-jwt`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: Login endpoint issuing a JWT required on every endpoint except login, refresh and register; owner-only mutations; local address; frontend login view at `/` linking to registration at `/register`.

## User Stories

### User Story 1 – Authenticate and obtain tokens (Priority: P1)

An account holder submits email and password and receives an access token and a refresh token.

**Why this priority**: every other endpoint is unusable until a token can be obtained.

**Independent Test**: `POST /login` with registered credentials returns a token pair; a protected endpoint accepts the access token and rejects a request without it.

**Acceptance Scenarios**:

1. **Given** a registered active owner, **When** valid credentials are submitted, **Then** a 200 returns `access_token`, `refresh_token`, `token_type` and `expires_in`.
2. **Given** an unknown email, a wrong password or a deactivated account, **Then** the same generic translated `invalid_credentials` error is returned with no hint of which case applied.
3. **Given** a malformed email, **Then** `invalid_credentials` is returned, not `invalid_email`, so no account-existence information leaks.
4. **Given** any failure, **Then** no credential, email or token appears in the response, logs or errors.
5. **Given** a request to any endpoint other than `/login`, `/refresh` and `/clinics/register` without a valid access token, **Then** a translated 401 `unauthorized` is returned.
6. **Given** an access token, **Then** its `sub` is the user UUID and it contains no email, name or surname.

### User Story 2 – Refresh an expired session (Priority: P1)

A client holding a valid refresh token obtains a new access token without re-entering credentials.

**Why this priority**: the access token is deliberately short-lived, so a refresh path is required to keep a session usable.

**Independent Test**: `POST /refresh` with a refresh token returns a new token pair; an access token or an expired refresh token is rejected.

**Acceptance Scenarios**:

1. **Given** a valid refresh token, **When** `/refresh` is called, **Then** a new token pair is returned.
2. **Given** an access token, an expired token, a token signed with another secret or a token with an unknown `typ`, **Then** a translated 401 `invalid_token` is returned.
3. **Given** a refresh token whose subject was deactivated after issuance, **Then** `/refresh` still succeeds until the token expires; this limit is documented as a shortcut.

### User Story 3 – Restrict mutations to the owning owner (Priority: P1)

Only an authenticated owner may create, update or delete clinics and their locals, and only for the clinic named in their token.

**Why this priority**: authentication without authorization would let any token holder alter any clinic's data.

**Independent Test**: an owner token can mutate its own clinic; a token for a different clinic receives 403 on the same URL.

**Acceptance Scenarios**:

1. **Given** an authenticated owner, **When** patching their own clinic, **Then** the change succeeds.
2. **Given** an authenticated owner, **When** patching another clinic's id, **Then** a translated 403 `forbidden` is returned.
3. **Given** an authenticated non-owner role, **Then** every mutation returns 403 and reads still succeed.
4. **Given** `POST /clinics` with no `clinic_id` in the path, **Then** only the `owner` role is checked.

### User Story 4 – Store a local's address (Priority: P2)

A clinic local carries an optional address.

**Why this priority**: locals currently have no address, which the appointment feature needs.

**Independent Test**: `address` round-trips through registration, create, list, get and update; existing rows without an address still load.

**Acceptance Scenarios**:

1. **Given** a registration or local-create payload with `address`, **Then** the value is stored and returned.
2. **Given** a payload without `address` or an existing row with none, **Then** `address` is `null` and no error occurs.
3. **Given** a fresh database, **When** `alembic upgrade head` runs, **Then** `clinic_locals.address` exists and is nullable.

### User Story 5 – Login and register views (Priority: P2)

The demo frontend shows a login view at `/` with a link to the registration view at `/register`.

**Why this priority**: the registration form is the only view today and there is no way to reach it from a login page.

**Independent Test**: `/` renders the login form and a link to `/register`; `/register` renders the existing registration form and a link back.

**Acceptance Scenarios**:

1. **Given** `/`, **Then** email and password fields, a submit button and a link labelled from the catalog pointing to `/register` are visible.
2. **Given** `/register`, **Then** the existing registration form, including the new address field, and a link back to `/` are visible.
3. **Given** a successful login, **Then** the access token is held in memory, the refresh token in `localStorage`, and the UI shows a catalogued success state.
4. **Given** a reload with a stored refresh token, **Then** `/refresh` is called and a new access token is obtained without re-entering credentials.
5. **Given** a successful registration submission, **Then** the browser navigates to `/` so the new owner can sign in.
6. **Given** any visible text, **Then** it resolves from the en/es catalogs.

## Edge Cases

- Missing, malformed, expired or wrongly typed tokens all return the same generic `unauthorized` or `invalid_token` id.
- A `CARE_JWT_SECRET` that is unset or empty fails startup before any request is served.
- Tokens do not carry an email, so the email normalization applied at registration is repeated at login to find the account.
- `address` longer than 200 characters is rejected structurally; a blank address is stored as `null`.
- `POST /clinics/register` stays public so a new owner can be created without a token.
- Deactivating a user does not revoke already-issued tokens; login is refused from then on.
- A password rotation does not invalidate existing tokens; no rotation endpoint exists yet.

## Requirements

### Functional Requirements

- **FR-001**: System MUST expose `POST /login` accepting `email` and `password` and returning `access_token`, `refresh_token`, `token_type` and `expires_in`.
- **FR-002**: System MUST expose `POST /refresh` accepting `refresh_token` and returning a new token pair.
- **FR-003**: Only `/login`, `/refresh` and `/clinics/register` MAY be called without a valid access token; all other endpoints MUST require one.
- **FR-004**: Tokens MUST be JWTs signed with HS256 via PyJWT. The signing key MUST come from `CARE_JWT_SECRET`, which MUST be required in every environment; an unset or empty value MUST fail startup.
- **FR-005**: Access tokens MUST expire after 30 minutes and refresh tokens after 7 days. Each MUST carry a `typ` claim (`access` or `refresh`) and `/refresh` MUST reject any other value.
- **FR-006**: Token claims MUST be `sub` (user UUID only), `clinic_id`, `role`, `iat`, `exp`, `typ`, `jti` (random token id so two tokens issued in the same second differ). No email, name, surname or password-derived value is permitted in a token.
- **FR-007**: Login MUST normalize the submitted email with `ensure_email`, verify the password with the existing `PasswordHasher` port, and refuse deactivated users. All failure cases MUST return the same translated `invalid_credentials` error.
- **FR-008**: System MUST define `UserLookup` and `TokenService` ports in `application/`, implemented in `infrastructure/`.
- **FR-009**: All clinic and local create, update and delete endpoints MUST require `role=owner` via an `only_owner` dependency, and MUST also require the path `clinic_id` to equal the token's `clinic_id`.
- **FR-010**: Reads MUST remain available to any authenticated user.
- **FR-011**: `ClinicLocal` MUST carry an optional `address` (`str | None`, max 200), persisted as a nullable `String(200)` column added by a new Alembic migration with no backfill.
- **FR-012**: `address` MUST round-trip through registration, local create, list, get and update DTOs, and MUST be included in `LocalUpdate`.
- **FR-013**: Semantic errors MUST use stable `message_id`s resolved from the en/es catalogs; new ids are `invalid_credentials`, `unauthorized`, `invalid_token`, `forbidden`.
- **FR-014**: Frontend MUST serve a login view at `/` and the registration view at `/register`, linked with plain anchors, without a routing dependency.
- **FR-018**: A successful `POST /clinics/register` MUST navigate the browser to `/`. Failed registrations MUST stay on `/register` and show the translated error. This supersedes feature 003 FR-008 (display of returned ids); the success-status catalogue entries are removed.
- **FR-015**: Frontend MUST keep the access token in memory and the refresh token in `localStorage`, and MUST call `/refresh` on reload when a refresh token exists.
- **FR-016**: All new frontend text MUST resolve from the en/es catalogs; adding a locale MUST require only a new catalog.
- **FR-017**: `build_app` MUST receive the token service explicitly so tests and production can supply different keys without touching inner layers.

### Key Entities

- **Token pair**: access token (30 min), refresh token (7 days), `token_type=bearer`, `expires_in` in seconds.
- **Principal**: the authenticated identity derived from an access token — user id, clinic id, role.
- **User**: unchanged from feature 002; `email`, `password_hash`, `is_active` reused.
- **ClinicLocal**: unchanged plus optional `address`.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| email submitted to `/login` | contact | Locate the account to verify the credential; Art. 6(1)(b) contract performance for staff accounts. |
| password submitted to `/login` | credential | Verify the account holder; never persisted in plaintext, never logged. |
| `sub` (user UUID) in tokens | pseudonymous ID | Identify the caller on subsequent requests without exposing an email. |
| `clinic_id`, `role` in tokens | authorization metadata | Enforce owner-only mutations without a database lookup per request. |
| `address` on a clinic local | corporate contact data | Locate the clinic premises; no personal data about a patient. |

No special-category health data (Art. 9) is processed by this feature. Art. 9(2)(h) does not apply yet.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b) — authentication of staff accounts to operate the clinic catalogue. Art. 9 is not triggered because no patient data exists in the system yet.
- **Retention**: tokens are the only new data store and are self-expiring. Access tokens live 30 minutes, refresh tokens 7 days — the shortest workable window for the demo. The signing key has no retention period and is never persisted by the application. `address` is retained with its clinic local and deleted on cascade.
- **Access & audit**: no clinical data is read or written by these endpoints, so no clinical audit events are emitted. Login attempts MUST NOT be logged with the email or credential; only stable message ids may appear in errors. When clinical reads/writes are added, their audit events MUST use the token's `sub` as the actor id.
- **Erasure / portability impact**: Art. 17 erasure of a user row makes new logins impossible immediately, but already-issued tokens remain valid until expiry. Art. 20 export is unchanged from feature 002. Tokens carry a UUID, not personal data, so they are outside the erasure scope but MUST be treated as credentials in any future logging or analytics.
- **Cross-feature exposure**: no email, password, token or address value reaches logs, errors, URLs or analytics. Tokens travel only in the `Authorization` header and in JSON response bodies over HTTPS in production; never in query strings. Error payloads carry stable ids only; the structural validation handler still returns `loc`/`type` only.
- **Encryption in transit**: production MUST serve both origins over HTTPS; development remains HTTP on localhost.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: A registered owner logs in and uses the returned access token on every existing endpoint.
- **SC-002**: Every protected endpoint returns 401 without a token; every mutation returns 403 for a non-owner or for another clinic's id.
- **SC-003**: No response, error, log or token payload contains an email, password, password hash or full name.
- **SC-004**: Wrong email, wrong password and deactivated account produce byte-identical error bodies.
- **SC-005**: An access token is rejected by `/refresh`; an expired or wrongly signed token is rejected by all protected endpoints.
- **SC-006**: `address` round-trips through all local endpoints and `alembic upgrade head` produces a nullable column.
- **SC-007**: `/` and `/register` both render with every visible string resolved from the catalogs, and a reload restores the session via `/refresh`.
- **SC-008**: The full existing test suite stays green with authenticated fixtures.
- **SC-009**: `CARE_JWT_SECRET` unset causes startup to fail before serving a request.

## Assumptions

- PyJWT is spelled `PyJWT`; the request said `PyHWT`, treated as a typo.
- Refresh tokens are self-contained JWTs, not database rows: no new table, no denylist, no revocation endpoint.
- `shortcut:` deactivation, password rotation and erasure do not revoke issued tokens; upgrade to a per-request `UserLookup` check or a short-lived denylist when clinical data is added.
- `only_owner` is a FastAPI dependency, not a Python decorator: decorating a route function hides its signature from FastAPI and prevents dependency injection.
- Only the `owner` role exists in practice because registration is the sole user-creation path; `admin`/`worker` remain in the enum.
- `POST /clinics` is gated by role only, since its path has no `clinic_id`.
- Frontend uses one Parcel HTML entry; `index.jsx` selects `Login` or `Register` by `window.location.pathname`. No client-side router and no second entry, so a stale dev server cannot silently serve the wrong view for `/register`.
- Token lifetimes are fixed constants, not configuration, since no deployment has asked for tuning.
- No login rate limiting, no CSRF protection (tokens are header-borne), no refresh-token rotation, no logout endpoint and no user CRUD.
