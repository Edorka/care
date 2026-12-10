# Feature Specification: Appointments

**Feature Branch**: `011-appointments`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: Replace the `AGENDA_COUNT = 0` from spec 007 with real appointments: domain entity, persistence, endpoints under `/clinic/locals/{url_name}/appointments`, room and worker overlap validation, clinical auditing, and an agenda + form in the frontend.

## Context and Deliberate Product-Criterion Change

Spec 007 introduced `frontend/src/AgendaPanel.jsx` with `export const AGENDA_COUNT = 0` and a comment `shortcut: no appointment endpoint yet, replace with GET /clinic/locals/{url_name}/agenda?date=... when the appointments spec lands`. That shortcut is consumed here with real data.

There is also an explicit barrier: `tests/integration/test_clinic_catalog_api.py::test_no_appointment_or_scan_routes_exist` (line 114) asserts over `/openapi.json` that `not any("appointment" in path or "scan" in path or "availability" in path for path in paths)`. That test encoded the spec 005 decision to keep the catalog free of appointments, scans, and availability. **This spec deliberately reverses that product criterion**: appointments become a first-class capability. Consequently, the implementation MUST remove or rewrite that assertion so that it prohibits only `scan` and `availability` and accepts the `appointments` route. This is neither a regression nor a patch: it is a scope change decided by the user and is recorded here as such. The barrier test is not simply deleted; it is replaced by an equivalent assertion that preserves the prohibition of the other two routes.

Delivery order: **spec 010** (catalog forms, frontend-only, in parallel implementation) comes **before** 011. The appointment form depends on the chained selectors from 010 (`Field` and the catalog-loading pattern). Splitting 011 into backend/frontend phases within this single spec is allowed; no `011a`/`011b` specs are created.

## User Stories

### User Story 1 – Register a valid appointment (Priority: P1)

An owner creates an appointment for a patient of their local, specifying procedure, worker, room, and start; the system computes the duration and rejects room or worker conflicts.

**Why this priority**: it is the write that originates all agenda data and concentrates the clinical risk (overlap) and privacy risk (reference to a patient).

**Independent Test**: with an existing local, patient, procedure, worker, and room, `POST /clinic/locals/{url_name}/appointments` returns 201; a second POST sharing a room or worker in an overlapping interval returns 409 with a catalogued `message_id` and no patient IDs.

**Acceptance Scenarios**:

1. **Given** a payload with `patient_id`, `procedure_type_id`, `worker_id`, `room_id`, and `starts_at` in UTC with timezone, **When** it is sent without `duration_minutes`, **Then** the appointment is created with `duration_minutes` taken from `procedure_type.duration_minutes` and 201 is returned.
2. **Given** a payload with an explicit positive `duration_minutes`, **When** it is sent, **Then** that value prevails over the procedure duration.
3. **Given** an existing appointment in `[start, start+duration)`, **When** another one is created that shares `room_id` or `worker_id` and whose interval intersects, **Then** 409 `appointment_conflict` is returned and nothing is written.
4. **Given** two appointments with a different room and a different worker, **When** they overlap in time, **Then** both are created without conflict.
5. **Given** an appointment that starts exactly when another ends (`start == previous_end`), **When** it is created, **Then** there is NO conflict (half-open intervals).
6. **Given** a `starts_at` without timezone or a `duration_minutes` ≤ 0, **When** it is sent, **Then** 422 is returned with `invalid_appointment_start` or `invalid_appointment_duration` respectively.
7. **Given** a non-existent `patient_id`, `procedure_type_id`, `worker_id`, or `room_id`, or one belonging to another local, **When** it is sent, **Then** 404 is returned with the `message_id` of the corresponding entity and the appointment is not created.
8. **Given** a successful write, **Then** exactly one `AuditEvent` is emitted with `actor_id` from the token `sub`, `action="create"`, `entity_type="appointment"`, `entity_id` of the appointment, and `occurred_at` UTC, without any patient value.

### User Story 2 – View the day's agenda (Priority: P1)

Any active authenticated user lists the appointments of a local for a date and retrieves a specific appointment.

**Why this priority**: it is the read that feeds `AgendaPanel` and the count badge; without it the frontend keeps showing the false zero.

**Independent Test**: `GET /clinic/locals/{url_name}/appointments?date=2026-12-10` returns only that day's appointments in UTC sorted by `starts_at`; each read emits an audit event.

**Acceptance Scenarios**:

1. **Given** appointments on three dates, **When** `?date=YYYY-MM-DD` is requested, **Then** only those of that UTC calendar day are returned, sorted by `starts_at` ascending.
2. **Given** an appointment starting at 23:30 UTC with duration 60, **When** its start date is requested, **Then** it appears even though its end falls on the next day; it is not duplicated on the following date.
3. **Given** `GET .../appointments/{appointment_id}`, **Then** the appointment is returned or 404 `appointment_not_found`.
4. **Given** a list of N appointments, **Then** N `AuditEvent` of `action="read"` are emitted; an individual read emits exactly one.
5. **Given** a request without a token or with an inactive user's token, **Then** 401 `unauthorized` is returned and no event is emitted.
6. **Given** a missing `date` or one with an invalid format, **Then** 422 is returned with the corresponding structural `message_id`; the raw error body is not returned.

### User Story 3 – Cancel an appointment (Priority: P2)

The owner deletes an appointment and the agenda stops showing it.

**Why this priority**: it completes the minimal management cycle without introducing editing (out of scope).

**Independent Test**: `DELETE .../appointments/{id}` returns 204, the appointment disappears from the listing, and a `delete` event is emitted.

**Acceptance Scenarios**:

1. **Given** an existing appointment, **When** an owner deletes it, **Then** 204 is returned and a later individual GET returns 404.
2. **Given** an authenticated worker, **When** they try to delete, **Then** 403 `forbidden` is returned and the appointment remains.
3. **Given** a successful deletion, **Then** exactly one `AuditEvent` is emitted with `action="delete"`.

### User Story 4 – The frontend agenda shows real appointments (Priority: P1)

`AgendaPanel`, the `LocalPanel` badge, and the patients view replace the constant zero with data from the endpoint.

**Why this priority**: it is the value visible to the user and the reason for this spec.

**Independent Test**: with two appointments today, `AgendaPanel` lists two rows with the time formatted by `Intl`, the badge shows `2`, and the patients view shows the same rows; with no appointments, `clinic.agenda_empty` is shown.

**Acceptance Scenarios**:

1. **Given** `AgendaPanel` mounted, **Then** it calls `GET /clinic/locals/{url_name}/appointments?date=<today UTC>` via `authenticated_get` and renders one row per appointment.
2. **Given** the `AGENDA_COUNT` constant and the `shortcut:` comment in `frontend/src/AgendaPanel.jsx`, **Then** they disappear; the count is derived from the response length.
3. **Given** `LocalPanel` and `ManagementView`, **Then** they stop importing `AGENDA_COUNT` and show the real count received by `AgendaPanel`.
4. **Given** an appointment time, **Then** it is formatted with `Intl.DateTimeFormat(locale, { timeStyle: "short" })` using the full region tag (`en-US`, `en-GB`, `es-ES`); never with string concatenation or a fixed AM/PM format.
5. **Given** a 401 on the request, **Then** the tokens are cleared and the user is redirected to `/login`; any other failure shows `status.generic_error` with no echo of the body.
6. **Given** new visible text, **Then** it is resolved with `t(locale, key)` in the `en` and `es` catalogs, with parity verified by `node --test`.

### User Story 5 – Create form with dependent selectors (Priority: P2)

The owner creates an appointment from the interface with four chained selectors over the existing catalogs.

**Why this priority**: it turns the API into a usable capability without adding new endpoints.

**Independent Test**: the form loads patients, procedures, workers, and rooms of the local, and choosing a procedure fills in the default duration; submission does a POST and refreshes the agenda.

**Acceptance Scenarios**:

1. **Given** the form, **Then** it offers four selects — patient, procedure, worker, room — populated with `GET .../patients`, `/procedure-types`, `/workers`, and `/rooms`.
2. **Given** the chained selectors of spec 010, **Then** they are reused as is; no loading logic or `Field` is duplicated.
3. **Given** the selection of a procedure, **Then** the duration field is preloaded with its `duration_minutes` and remains editable.
4. **Given** a `datetime-local`, **Then** it is converted to a UTC `starts_at` with timezone before the POST; a naive local time is not sent.
5. **Given** a 409 from the backend, **Then** the catalogued text of the received `message_id` is shown and the form keeps the entered values.
6. **Given** a successful creation, **Then** the day's agenda is refreshed without reloading the page.

## Edge Cases

- **Time zones**: `starts_at` is always stored and compared in UTC with timezone (`datetime`, not `date`). The `?date=` filter defines the **UTC** calendar day, not the browser's local day; `shortcut:` there is no conversion to the clinic's time zone, add it when a per-local time zone exists. The frontend explicitly converts its `datetime-local` to UTC.
- **Zero or negative duration**: rejected with `InvalidDuration` → 422 `invalid_duration` (the error and its `message_id` already exist from spec 005; they are reused, not duplicated). The duration inherited from `procedure_type.duration_minutes` passes through `ensure_duration` in the `Appointment` entity.
- **An appointment that starts exactly when another ends**: NOT a conflict. Intervals are `[start, start+duration)`; the condition is `new_start < existing_end and existing_start < new_end`. Equality at either endpoint allows the appointment.
- **Partial overlap and containment**: a short appointment inside a long one, a long one wrapping another, and two appointments with the same `starts_at` conflict; all three cases are tested with explicit, heterogeneous durations.
- **Same patient, two different rooms at the same time**: not validated in this version (user decision); only `room_id` and `worker_id` are resources subject to conflict.
- **Cascade deletion with the local**: `appointments.local_id` and `patient_id` carry `ON DELETE CASCADE`; deleting the local deletes its appointments. Deleting a patient propagates deletion to their appointments. Deleting a room, worker, or procedure is NOT covered by FK in this first version; `shortcut:` add the FKs and their deletion policy when appointment editing exists.
- **409 without returning patient IDs**: the conflict response contains only `{"message_id": "appointment_conflict", "detail": <catalogued text>}`. It never includes `patient_id`, `clinical_record_number`, nor the IDs of the conflicting appointments. The raw domain `detail` is never exposed.
- **Cross-local references**: the four IDs are resolved with `get(local_id, id)` of their repository; a valid ID from another local is treated as not found (404), not as a conflict.
- **Appointments from another day in the interval**: an appointment crossing UTC midnight is returned only on the day of its `starts_at`.
- **No appointments**: `AgendaPanel` shows `clinic.agenda_empty` and the badge shows `0` derived from `[]`, with no invented rows.
- **Structural errors**: `RequestValidationError` still returns only `loc`/`type` via `structural_error`; a payload with a malformed UUID does not leak values.
- **Audit of empty reads**: a `GET` returning `[]` emits no events (no access to clinical data); an individual `GET` for a non-existent appointment emits no event because it fails before reading.
- **Concurrency**: validation in the use case against the repository is not a database constraint; two simultaneous POSTs can create an overlap. `shortcut:` there is no transactional lock or exclusion constraint; see Complexity Tracking.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add the `Appointment` domain entity in `backend/care/domain/` with `id`, `local_id`, `patient_id`, `procedure_type_id`, `worker_id`, `room_id`, `starts_at` (`datetime` UTC with timezone), and `duration_minutes`, with a `register` constructor that validates start and duration.
- **FR-002**: System MUST add the domain errors `AppointmentNotFound`, `AppointmentConflict`, and `InvalidAppointmentStart` in `backend/care/domain/appointment.py`, without importing frameworks. Invalid duration reuses `InvalidDuration` from spec 005.
- **FR-003**: System MUST add the `AppointmentRepository` port in `backend/care/domain/clinic_catalog_repository.py` (alongside the existing ports) with `add`, `get`, `list_for_local`, `list_for_date`, `delete`; the port belongs to the layer that consumes it.
- **FR-004**: System MUST expose `starts_at` and `ends_at` as a half-open interval `[start, start+duration)` for comparison, without persisting `ends_at` as a redundant column.
- **FR-005**: System MUST add the use cases `add_appointment`, `list_appointments`, `get_appointment`, and `delete_appointment` in `backend/care/application/`, reusing `emit_audit()` and `AuditEvent` from `application/ports.py`.
- **FR-006**: `add_appointment` MUST resolve `patient_id`, `procedure_type_id`, `worker_id`, and `room_id` against their repositories with the `local_id` from the route; MUST take `duration_minutes` from `procedure_type.duration_minutes` when the payload does not send it; MUST validate `room_id` and `worker_id` overlaps in the use case against `AppointmentRepository.list_for_local`/`list_for_date`, never in SQL nor in the HTTP layer.
- **FR-007**: Overlap validation MUST be testable with an in-memory adapter: the use case cannot depend on SQLAlchemy or `Session`.
- **FR-008**: System MUST add `AppointmentModel` in `backend/care/infrastructure/persistence/models.py` and the `appointment_to_model` / `appointment_to_domain` mappings, reusing the existing `timestamp_to_string` / `string_to_timestamp`. ORM models MUST remain only in `infrastructure/`.
- **FR-009**: System MUST add the additive Alembic migration `migrations/versions/0006_appointments.py` (`down_revision = "0005"`) creating the `appointments` table with FK `local_id` and `patient_id` `ON DELETE CASCADE`, `String(36)` columns for IDs, `String(40)` for `starts_at`, and `Integer` for `duration_minutes`, plus an index on `(local_id, starts_at)`. The migration runs in the `migrate` init container of the spec 008 deployment; the manifest is not modified.
- **FR-010**: System MUST add `SqlAppointmentRepository` in `backend/care/infrastructure/persistence/`, implementing the port; `list_for_date` filters by the UTC day of `starts_at` and sorts by `starts_at`.
- **FR-011**: System MUST add `AppointmentCreate` and `AppointmentOut` in `backend/care/infrastructure/http/schemas.py`: `AppointmentCreate` with `patient_id`, `procedure_type_id`, `worker_id`, `room_id`, `starts_at: datetime`, and `duration_minutes: int | None = None`; `AppointmentOut` with all entity fields. `AppointmentOut` MUST NOT include `clinical_record_number` nor any patient data beyond `patient_id`.
- **FR-012**: System MUST register the four new errors in `ERROR_MESSAGE_IDS` of `backend/care/infrastructure/http/app.py` and their `message_id` in both catalogs of `backend/care/infrastructure/http/i18n.py`: `appointment_not_found` (404), `appointment_conflict` (409), `invalid_appointment_start` (422), `invalid_appointment_duration` (422). 409 errors MUST use a catalogued `message_id`, never the raw domain `detail`.
- **FR-013**: System MUST expose `POST`, `GET` (collection with `?date=`), and `DELETE /clinic/locals/{url_name}/appointments/{appointment_id}` in `app.py`, plus `GET .../appointments/{appointment_id}`, using `resolve_local(url_name, session, principal)` and the existing authenticated `principal`. Mutations (`POST`, `DELETE`) MUST carry `dependencies=[owner]`; reads accept any active authenticated user.
- **FR-014**: Every appointment read and write MUST emit an `AuditEvent` because an appointment references a patient (constitution I, GDPR Art. 9): one event per appointment in `list`, one in `get`, one in `add`, and one in `delete`, with `entity_type="appointment"` and the appointment's `entity_id`. The already-existing `SqlAuditEventRepository` is used.
- **FR-015**: System MUST remove or rewrite `test_no_appointment_or_scan_routes_exist` in `tests/integration/test_clinic_catalog_api.py` so it accepts `appointments` and still prohibits `scan` and `availability`, documenting the deliberate criterion change (section "Context and Deliberate Product-Criterion Change").
- **FR-016**: System MUST add unit tests for overlap in `tests/unit/` with an in-memory adapter and explicit heterogeneous durations, covering endpoint equality, containment, same `starts_at`, different room, and different worker.
- **FR-017**: System MUST add API integration tests in `tests/integration/` covering 201/409/422/404/401/403, the `?date=` filter, ordering, absence of patient IDs in the 409, and the exact audit event count.
- **FR-018**: System MUST add a repository contract test in `tests/contract/` that runs the same suite against the in-memory adapter and `SqlAppointmentRepository` over `memory_session_factory()` from `tests/conftest.py`.
- **FR-019**: System MUST replace `AGENDA_COUNT` and the `shortcut:` comment in `frontend/src/AgendaPanel.jsx` with a `GET .../appointments?date=...` call via `authenticated_get`, and MUST update `frontend/src/LocalPanel.jsx` and `frontend/src/ManagementView.jsx` so they consume the real count.
- **FR-020**: System MUST add a create form with four dependent selects (patient, procedure, worker, room) reusing the chained selectors of spec 010, with `datetime-local` to UTC conversion and agenda refresh after creation.
- **FR-021**: Times MUST be formatted with `Intl.DateTimeFormat(locale, { timeStyle: "short" })` and the region tag of `LOCALES` (`en-US`, `en-GB`, `es-ES`); concatenating strings to compose times is prohibited.
- **FR-022**: System MUST add the new keys to both `en` and `es` catalogs of `frontend/src/messages.js` (including those of the error `message_id` shown in the form) and extend `frontend/test/helpers.test.mjs` with the parity check; `npm run build` and `node --test` MUST still pass.
- **FR-023**: System MUST NOT add new dependencies (neither backend nor frontend), MUST NOT create `011a`/`011b` specs, MUST NOT add editing (`PATCH`), scanning, or availability endpoints, and MUST NOT modify the HTTP schema of the existing catalogs.
- **FR-024**: System MUST NOT include any patient identifier in logs, errors, URLs, or analytics; routes contain only `url_name` (business slug) and the opaque `appointment_id`.

### Key Entities

- **Appointment**: a booking of clinical care. References `Patient`, `ProcedureType`, `Worker`, and `Room` within the same `ClinicLocal`; defines an interval `[starts_at, starts_at + duration_minutes)` in UTC. Its `patient_id` is special-category health data.
- **AuditEvent**: already-existing immutable record; this feature emits it with `entity_type="appointment"` and only pseudonymous references.
- **AgendaPanel**: frontend view that lists a day's appointments and publishes their count.
- **`appointments` section of `CreateForm`**: create form with four dependent selectors.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `Appointment.patient_id` | **health / special category (Art. 9)** — pseudonymous identifier linking a person to a clinical act | Identify the recipient of the healthcare service. Basis Art. 9(2)(h) (provision of healthcare) + Art. 6(1)(b). It is clinical data in itself: its mere presence reveals that a person has a dental appointment. |
| `Appointment.starts_at` | health (clinical metadata) | Place the care act in time; needed for the service and to avoid double assignment. Art. 9(2)(h). Combined with `patient_id` it is health data. |
| `Appointment.duration_minutes` | health (clinical metadata) | Size the act and validate overlaps. Art. 9(2)(h). |
| `Appointment.procedure_type_id` | health (clinical metadata) | Reference to the scheduled clinical act; reveals the type of treatment. Art. 9(2)(h). |
| `Appointment.room_id` | non-personal operational data | Assign the physical space and detect room conflicts. Art. 6(1)(b) / outside the material scope of Art. 9. |
| `Appointment.worker_id` | staff ID (pseudonymous) | Assign staff and detect schedule overlaps. Art. 6(1)(b) staff management; it is not patient data. |
| `Appointment.local_id` | non-personal premises data | Limit processing to the local authorized by `principal.clinic_id`. Outside the material scope of Art. 9. |
| `Appointment.id` | pseudonymous record ID | Reference the appointment in reads and deletions. It is NOT a patient identifier. |
| `AuditEvent.actor_id`, `action`, `entity_type`, `entity_id`, `occurred_at` | pseudonymous staff/access data | Traceability of access to clinical data: Art. 9(2)(h) + Art. 5(2) accountability. Contains no patient values. |

No name, contact, diagnosis, clinical note, or `clinical_record_number` is stored in the appointment. The appointment includes no free-text field that could contain health data.

### Processing Rules

- **Purpose & lawful basis**: **Art. 9(2)(h)** — provision of healthcare (planning and recording of clinical acts), with Art. 6(1)(b) as the basis for performance of the care relationship, and applicable LOPDGDD. Minimization is met: only the six fields decided by the user (`patient_id`, `procedure_type_id`, `worker_id`, `room_id`, `starts_at`, `duration_minutes`), none added "just in case". There is no analytics, marketing, or profiling purpose.
- **Retention**: appointments persist while the local exists and are deleted in cascade when the local is deleted (`ON DELETE CASCADE` on `local_id`) or when the patient is deleted (`ON DELETE CASCADE` on `patient_id`), in line with spec 005. There is no independent retention or historical archiving in this version; `shortcut:` define a legal clinical retention policy (medical record periods) before using the system with real data. `AuditEvent` records are append-only, survive appointment deletion, and contain no patient values, so they fall outside the scope of erasure (spec 005).
- **Access & audit**: reads (`GET` collection and individual) for any **active** authenticated user; writes (`POST`, `DELETE`) restricted to `owner` via `dependencies=[owner]`, like the rest of the catalog. `resolve_local` guarantees that `url_name` belongs to `principal.clinic_id`. **Every appointment read and write emits an `AuditEvent`** because the appointment references a patient: `add` → 1 `create` event; `list` → 1 `read` event per returned appointment; `get` → 1 `read` event; `delete` → 1 `delete` event. `emit_audit()` from `application/catalog_use_cases.py` and `SqlAuditEventRepository` are reused. The event stores `actor_id` (token `sub`), `action`, `entity_type="appointment"`, `entity_id` (appointment UUID), and `occurred_at` UTC; never `patient_id` as a patient value in the audit payload, nor `clinical_record_number`.
- **Erasure / portability impact**: **Art. 17** — deleting a `Patient` via `DELETE .../patients/{patient_id}` propagates deletion to all their appointments through the `patient_id ON DELETE CASCADE` FK; deleting the local propagates to all its appointments. The frontend agenda refreshes and stops showing them. Audit events remain but contain only pseudonymous references, per the criterion already accepted in spec 005. **Art. 20** — portability is satisfied with `GET .../appointments/{appointment_id}` and the date listing, which return all stored fields of the appointment; no export endpoint is added because it was not requested. `shortcut:` aggregated portability per patient would require a dedicated endpoint; add it when requested, never exposing it by URL with the patient identifier.
- **Cross-feature exposure**: **Explicit confirmation: NO patient identifier appears in logs, errors, URLs, or analytics.** URLs carry only `url_name` (business name slug) and `appointment_id` (opaque appointment UUID), never `patient_id` nor `clinical_record_number`. There are no analytics or telemetry calls in the feature. Domain errors are translated exclusively to stable `message_id` via `ERROR_MESSAGE_IDS` + `localized_error` + `translate`; the **`409 appointment_conflict` uses a catalogued `message_id` and never the raw `detail`**, and its body does not include `patient_id`, `clinical_record_number`, nor the IDs of the conflicting appointments. `structural_error` still returns only `loc`/`type`. Integration tests verify that `patient_id`/`clinical_record_number` do not appear in the body of any error response. The frontend never renders the raw body of an error: it converges on `status.generic_error` or the catalogued text of the `message_id`. `starts_at` from server logs (if any) is not written; the feature adds no logging statement.
- **Encryption**: in transit, HTTPS of the spec 008 deployment; at rest, the PostgreSQL database of the same deployment. The debt documented in spec 007 remains: `shortcut:` column-level encryption of clinical identifiers is still pending and MUST be resolved before introducing real patient data; `demo.notice` remains visible in all protected views.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: `POST` without `duration_minutes` creates the appointment with the `ProcedureType` duration; with an explicit duration, it prevails. Both cases pass in an integration test.
- **SC-002**: Overlap unit tests cover at least 8 cases (endpoint equality, containment in both directions, same start, partial overlap, different room, different worker, duration 0, start without timezone) and pass with an in-memory adapter without SQLAlchemy.
- **SC-003**: A `POST` with a room or worker overlap returns **409 `appointment_conflict`**; the body contains only `message_id` and translated `detail`, and a test asserts it contains no `patient_id`, nor `clinical_record_number`, nor appointment IDs.
- **SC-004**: `GET .../appointments?date=YYYY-MM-DD` returns only that UTC day's appointments, sorted by `starts_at`; a 23:30+60 min appointment appears only once.
- **SC-005**: Every operation emits exactly the expected number of `AuditEvent` (1 per add/get/delete, N per list of N appointments) with `entity_type="appointment"`; a test counts rows in `AuditEventModel` before and after.
- **SC-006**: `alembic upgrade head` from `0005` to `0006` creates `appointments` with the two `ON DELETE CASCADE` FKs and the `(local_id, starts_at)` index; the `migrate` init container of spec 008 applies it with no changes to the manifest.
- **SC-007**: The repository contract test passes against the in-memory adapter and against in-memory SQLite, showing that the inner layers do not depend on the ORM.
- **SC-008**: `test_no_appointment_or_scan_routes_exist` is rewritten: `/openapi.json` contains the `appointments` routes and still contains no `scan` nor `availability`; the full `pytest` suite stays green.
- **SC-009**: `AGENDA_COUNT` and the `shortcut:` comment no longer exist in `frontend/src/AgendaPanel.jsx`; with 2 appointments today, the badge shows `2` and `AgendaPanel` and `ManagementView` render 2 rows.
- **SC-010**: Times are formatted with `Intl.DateTimeFormat(locale, {timeStyle:"short"})`; `en-US`, `en-GB`, and `es-ES` produce the expected output for the same UTC time, with no string concatenation in the code.
- **SC-011**: All new keys exist with a non-empty value in `en` and `es` (frontend and backend), parity is verified by `node --test frontend/test/helpers.test.mjs`, and `npm run build` passes.
- **SC-012**: No patient identifier appears in logs, error bodies, URLs, or analytics; no raw domain `detail` is returned in a 409.
- **SC-013**: Zero new dependencies; zero `011a`/`011b` specs; zero `PATCH`/`scan`/`availability` routes.

## Assumptions

- User decision: minimal fields `patient_id`, `procedure_type_id`, `worker_id`, `room_id`, `starts_at`, and `duration_minutes` (inherited from `procedure_type.duration_minutes` if not sent). There are no `notes`, `status`, `reason`, `color`, or contact fields.
- User decision: room and worker overlaps **ARE** validated in this first version; the condition is intersection of half-open intervals sharing `room_id` **or** `worker_id`. Overlap of the same patient is not validated.
- User decision: validation is done **in the use case against the repository**, not in SQL, so it is testable with an in-memory adapter. The concurrency window documented in Complexity Tracking is accepted.
- User decision: `starts_at` in UTC **with timezone**. The day of the `?date=` filter is the UTC calendar day.
- User decision: delivery order **spec 010 → spec 011**; 011 depends on 010 for the form's chained selectors. If 010 is not yet merged when the frontend phase starts, that phase waits; the backend phase is independent.
- User decision: splitting 011 into backend/frontend phases within a single spec is allowed; no sub-specs are created.
- The spec 009 seed populated 301 `ProcedureType` with a uniform `duration_minutes = 30`. That data **does not test heterogeneous durations**: overlap tests MUST set distinct explicit durations (15/30/45/60/90) and not rely on the seed.
- `ProcedureType.name` still stores text in Spanish (debt documented in the spec 009 plan). This feature adds no new localized text to the model: times are formatted with `Intl` at presentation.
- `emit_audit()`, `AuditEvent`, `SqlAuditEventRepository`, `resolve_local`, `authenticated_get`, `LOCALES`, `t(locale, key)`, and `memory_session_factory()` are reused unchanged. No second audit emitter or second fetch helper is created.
- `AppointmentOut` returns `patient_id` because the form/agenda need to correlate the appointment; it is considered clinical data and therefore ALL access is audited. The embedded `Patient` object is not returned.
- Appointment editing (`PATCH`), availability, resource scanning, per-local time zones, and the database exclusion constraint are out of scope.
- `demo.notice` and the warning not to use real patient data remain visible; this feature does not change the demo nature of the frontend.
