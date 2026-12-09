# Feature Specification: Singleton Clinic URL and Local URL Names

**Feature Branch**: `006-singleton-clinic-url`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: Because a user belongs to exactly one clinic, replace `/clinics/{clinic_id}` with `/clinic` on all authenticated routes and derive it from the token. Give each clinic local an auto-generated `url_name` slug, similar to the name the owner specified, and use it as the local path segment instead of the UUID.

## User Stories

### User Story 1 – Address the caller's clinic without an id (Priority: P1)

An authenticated user reads and updates their own clinic at `/clinic` without supplying or seeing a clinic id in the URL.

**Why this priority**: the clinic id in every path is redundant with the `clinic_id` claim in the access token and leaks an internal identifier into URLs.

**Independent Test**: `GET /clinic` returns the caller's clinic; `PATCH /clinic` updates it; `DELETE /clinic` removes it; no `/clinics/{id}` route remains in the OpenAPI schema.

**Acceptance Scenarios**:

1. **Given** an authenticated owner, **When** `GET /clinic` is called, **Then** the clinic from the token's `clinic_id` is returned.
2. **Given** an authenticated owner, **When** `PATCH /clinic` is called with a new name or brand color, **Then** only the token's clinic changes.
3. **Given** an authenticated owner, **When** `DELETE /clinic` is called, **Then** the clinic, its locals, its users and all catalogue rows cascade away and the caller's token stops working.
4. **Given** a token for clinic A, **When** any `/clinic/...` route is called, **Then** the response never reflects clinic B's data.
5. **Given** a request to `/clinics/{clinic_id}` or `/clinics`, **Then** a 404 is returned; the paths no longer exist.
6. **Given** `/clinics/register`, **Then** it remains public and unchanged apart from returning the new `url_name`.

### User Story 2 – Auto-generate a local's url_name (Priority: P1)

Each clinic local carries a URL-safe `url_name` derived from the name the owner supplied.

**Why this priority**: the slug is the new local path segment, so it must exist before any local route can be rewritten.

**Independent Test**: registering a local named `Centro Norte` yields `url_name = "centro-norte"`, and the value round-trips through every local DTO.

**Acceptance Scenarios**:

1. **Given** a local name `Centro Norte`, **When** registered, **Then** `url_name` is `centro-norte`.
2. **Given** accented or mixed-case names such as `Clínica Niños del Sur`, **Then** the slug is `clinica-ninos-del-sur` (ASCII-folded, lowercase, hyphenated).
3. **Given** punctuation, repeated spaces or symbols, **Then** they collapse to single hyphens and leading/trailing hyphens are removed.
4. **Given** a name whose slug would be empty, **Then** `invalid_name` is returned.
5. **Given** a rename via `PATCH`, **Then** `url_name` is regenerated from the new name.
6. **Given** two locals in the same clinic whose names produce the same slug, **Then** the second gets a numeric suffix (`centro`, `centro-2`, `centro-3`) and a translated `url_name_conflict` is never surfaced to the client.
7. **Given** locals in different clinics with the same name, **Then** both may keep the same slug; uniqueness is per clinic.
8. **Given** an existing row without a `url_name`, **When** `alembic upgrade head` runs, **Then** it receives a slug derived from its name, with the same collision rule.

### User Story 3 – Use url_name as the local path segment (Priority: P1)

All local and catalogue routes address a local by its `url_name` instead of its UUID.

**Why this priority**: this is the point of introducing the slug.

**Independent Test**: `/clinic/locals/centro-norte/rooms` creates and lists rooms for that local; a request with another local's slug returns that local's data or a translated 404.

**Acceptance Scenarios**:

1. **Given** a local with `url_name = "centro-norte"`, **When** `GET /clinic/locals/centro-norte` is called, **Then** the local is returned with both `id` and `url_name`.
2. **Given** a slug not belonging to the caller's clinic, **Then** a translated 404 `local_not_found` is returned.
3. **Given** a slug that exists in another clinic, **Then** `local_not_found` is returned; no existence information leaks across clinics.
4. **Given** `POST /clinic/locals`, **Then** the new local is returned with its generated slug.
5. **Given** `PATCH /clinic/locals/{url_name}` renaming the local, **Then** the response carries the new slug and the old slug stops resolving.
6. **Given** a UUID in the local path segment, **Then** `local_not_found` is returned; UUIDs are no longer accepted as local identifiers.
7. **Given** any catalogue route (`/clinic/locals/{url_name}/patients`, `/rooms`, `/resources`, `/workers`, `/procedure-types`), **Then** it resolves the local by slug and scopes all rows to that local.

### User Story 4 – Error and authorization behaviour is preserved (Priority: P1)

The URL redesign does not weaken the feature 004/005 authorization rules.

**Why this priority**: removing the path `clinic_id` removes the value `only_owner` currently compares against the token, so the guard must be rewritten, not deleted.

**Independent Test**: a non-owner gets 403 on every `/clinic/...` mutation and 200 on reads; a deactivated user's token gets 401; translated errors still resolve in en/es.

**Acceptance Scenarios**:

1. **Given** an authenticated non-owner, **When** any `/clinic/...` mutation is called, **Then** a translated 403 `forbidden` is returned.
2. **Given** an authenticated non-owner, **When** any `/clinic/...` read is called, **Then** it succeeds using the token's `clinic_id`.
3. **Given** a deactivated user's still-valid token, **Then** 401 `unauthorized` is returned.
4. **Given** the `only_owner` dependency, **Then** it no longer reads `clinic_id` from `request.path_params` and instead relies solely on the principal's role, since the clinic is now implicit.
5. **Given** every existing semantic error id from features 001–005, **Then** it still resolves in both catalogs.

## Edge Cases

- `url_name` is generated server-side; clients cannot set or override it. `LocalCreate`/`LocalUpdate` reject an unexpected `url_name` field via structural validation.
- Slug generation uses Unicode NFKD normalization to strip accents, keeps `[a-z0-9]`, and replaces every other run of characters with a single `-`.
- Maximum slug length is 120 characters, matching the name column; truncation happens on a hyphen boundary where possible.
- A rename that produces a slug already used by another local in the same clinic receives the next numeric suffix.
- `url_name` is unique per clinic, not globally; the migration backfill must resolve collisions deterministically by existing row order.
- `clinic_id` remains in the token and in domain entities; only its appearance in URLs is removed.
- `RegistrationOut` keeps `clinic_id` and `local_id` so the public registration response is unchanged for existing clients, and adds `url_name`.
- `ClinicOut` keeps `id`; the id is still useful as a stable internal reference in responses, just never in a URL.
- `/clinics/register` stays the only plural path; no redirect aliases are added for the removed routes.
- `GET /clinics` (list) and `POST /clinics` (create) are removed: a user has exactly one clinic, created at registration. Their use cases and repository methods remain, since the domain still supports them.

## Requirements

### Functional Requirements

- **FR-001**: System MUST expose `GET /clinic`, `PATCH /clinic` and `DELETE /clinic`, deriving the clinic id exclusively from the authenticated principal's `clinic_id`.
- **FR-002**: System MUST remove `GET /clinics`, `POST /clinics`, `GET /clinics/{clinic_id}`, `PATCH /clinics/{clinic_id}`, `DELETE /clinics/{clinic_id}` and every `/clinics/{clinic_id}/locals/...` route. Only `POST /clinics/register` remains under `/clinics`.
- **FR-003**: System MUST expose local and catalogue routes under `/clinic/locals/{url_name}` for `GET`, `PATCH`, `DELETE` on the local and for all five catalogue collections with their item sub-routes.
- **FR-004**: `ClinicLocal` MUST carry `url_name: str`, generated by a domain function `slugify(name) -> str` using stdlib `unicodedata` + `re`, with no new dependency.
- **FR-005**: `slugify` MUST lowercase, strip accents, replace non-`[a-z0-9]` runs with a single `-`, strip leading/trailing hyphens, and raise `EmptyName` when the result is empty.
- **FR-006**: `ClinicLocal.register` and `ClinicLocal.rename` MUST set `url_name` from `name`. A new `change_url_name` method MUST exist for the repository's collision resolution.
- **FR-007**: `ClinicLocalRepository` MUST gain `get_by_url_name(clinic_id, url_name) -> ClinicLocal` and `url_name_exists(clinic_id, url_name, excluding_id) -> bool`; `SqlClinicLocalRepository` MUST implement them scoped by `clinic_id`.
- **FR-008**: System MUST resolve slug collisions per clinic by appending `-2`, `-3`, … at registration, on rename and during migration backfill, using the existing repository's `list_for_clinic` to find taken slugs. No `url_name_conflict` error is exposed to clients.
- **FR-009**: `LocalOut` MUST include `url_name`; `LocalCreate` and `LocalUpdate` MUST NOT accept it; `RegistrationOut` MUST add `url_name`.
- **FR-010**: `SqlClinicLocalRepository.save` MUST persist `url_name`; all local and catalogue repository mappers MUST round-trip it.
- **FR-011**: System MUST add Alembic migration `0005` adding `clinic_locals.url_name` as a nullable `String(120)`, backfilling it from `name` with the collision rule in a deterministic order, then making it non-nullable and adding `UniqueConstraint("clinic_id", "url_name")`. `downgrade` MUST drop the column and constraint.
- **FR-012**: Every `/clinic/...` route MUST resolve the local by slug via `get_by_url_name(principal.clinic_id, url_name)` and pass the resulting `local.id` to existing use cases and repositories. A miss MUST raise `LocalNotFound`.
- **FR-013**: `only_owner` MUST check `principal.role == Role.OWNER` and MUST NOT read `clinic_id` from `request.path_params`; the clinic scope is guaranteed by the token-derived id used by every use case.
- **FR-014**: `authenticated_principal` MUST continue verifying the token subject against an active user (feature 005 FR-015).
- **FR-015**: Every catalogue route MUST keep emitting the same audit events and MUST keep its local-scoping guarantees; resolving the local by slug MUST NOT bypass the `local_id` filters in the catalogue repositories.
- **FR-016**: No new `message_id` is added for the slug itself; `local_not_found` and `empty_name` are reused. `invalid_name` in US2 maps to the existing `empty_name`.
- **FR-017**: System MUST NOT add any new third-party dependency and MUST NOT add frontend views.
- **FR-018**: The full existing test suite MUST be updated to the new URLs and stay green, with new tests for slug generation, collision suffixes, rename behaviour and cross-clinic slug isolation.

### Key Entities

- **Clinic**: unchanged; now addressed implicitly by the caller's token.
- **ClinicLocal**: unchanged plus `url_name`, a per-clinic unique ASCII slug derived from `name`.
- **Catalogue entities**: unchanged; still scoped by `local_id`, reached through a slug path segment.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `ClinicLocal.url_name` | non-personal operational data | Human-readable routing for a clinic premises; derived from a business name, contains no personal data. |
| `clinic_id` in access token | pseudonymous organization ID | Same as feature 004; now the sole source of clinic scope. |
| `local_id` in responses | non-personal operational ID | Stable internal reference; unchanged. |

No new personal data is collected. No patient data is added, moved or exposed by this feature. Patient records remain pseudonymous as in feature 005.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b) for staff and operational data; Art. 9 is not newly triggered. The slug exists to make URLs readable and to remove internal UUIDs from paths.
- **Retention**: `url_name` lives with its local and is deleted on cascade. Slugs are not logged separately.
- **Access & audit**: all clinical reads/writes still emit the feature 005 audit events with the token's `sub` as actor. Removing `clinic_id` from paths does not change audit content. No audit row contains a slug or patient value.
- **Erasure / portability impact**: unchanged from feature 005. Erasing a clinic cascades to its locals and slugs. A renamed local keeps its `id`, so existing catalogue rows and audit references stay valid.
- **Cross-feature exposure**: no patient identifier appears in any URL, log, error or analytics. Slugs appear in URLs by design but are business names, not patient data. Removing `clinic_id` from URLs reduces identifier exposure. Errors still carry stable `message_id`s only.
- **Encryption**: unchanged; encryption in transit via production HTTPS; encryption at rest for identifying patient data remains a feature 006+ concern documented in spec 005.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: `GET /clinic`, `PATCH /clinic` and `DELETE /clinic` operate on the token's clinic with no id in the URL.
- **SC-002**: The OpenAPI schema contains no `/clinics` path other than `/clinics/register` and no path containing `{clinic_id}`.
- **SC-003**: A local named `Clínica Niños del Sur` yields `clinica-ninos-del-sur` and resolves at `/clinic/locals/clinica-ninos-del-sur`.
- **SC-004**: Two locals with the same name in one clinic get `centro` and `centro-2`; the same name in two clinics both yield `centro`.
- **SC-005**: Renaming a local changes its slug, the old slug returns 404, and all catalogue rows remain reachable under the new slug.
- **SC-006**: `alembic upgrade head` from `0004` backfills existing locals with collision-free slugs and enforces the per-clinic unique constraint; `downgrade` reverses it.
- **SC-007**: Non-owner mutations return 403, non-owner reads return 200, deactivated users return 401, and all translated errors still resolve in en/es.
- **SC-008**: No patient value or `clinic_id` appears in any URL; audit events are unchanged in count and content for patient operations.
- **SC-009**: The full test suite stays green and no new dependency is added.

## Assumptions

- "One clinic per user" is enforced by the token's `clinic_id`; the `User.clinic_id` column and the `Clinic` entity remain.
- The plural `/clinics/register` path is kept for backward compatibility of the public registration endpoint and the demo frontend; no other plural path survives.
- `url_name` is derived, never user-supplied, so no slug-format validation error id is needed.
- Slug collision suffixes are assigned by the use case, not by a database default, so SQLite and PostgreSQL behave identically.
- Migration backfill resolves collisions by `name, id` order so repeated upgrades are deterministic; existing rows keep their UUID `id`. A legacy row whose name produces no slug at all receives the fallback `local` (with suffix if needed) so the migration never aborts; new registrations reject such names with `empty_name` instead.
- `ClinicOut.id` and `RegistrationOut.clinic_id`/`local_id` stay in response bodies — only URLs change.
- Removing `GET /clinics` and `POST /clinics` does not remove their use cases or repository methods; the domain layer is not pruned speculatively.
- `shortcut:` no redirect aliases are provided for the removed routes; clients must migrate. Add 301 redirects only if a deployed caller requires them.
