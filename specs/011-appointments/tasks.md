# Tasks: Appointments

**Input**: plan.md + spec.md from `specs/011-appointments/`
**Prerequisites**: constitution gate of `plan.md` in PASS; **spec 010 completed before the frontend phase**

Status: **complete and verified in the spec 008 deployment**. The documentation
artifacts were drafted by a subagent with a more granular breakdown; this file
is rewritten to reflect exactly the implemented files.

## Phase 1: Setup

- [x] T001 [P] `specs/011-appointments/spec.md` with the complete "Privacy & Data Protection" section and the justification of the deliberate criterion change over `test_no_appointment_or_scan_routes_exist`
- [x] T002 [P] `specs/011-appointments/plan.md` with the constitution gate and Complexity Tracking with the `shortcut:`
- [x] T003 [P] `specs/011-appointments/tasks.md`
- [x] T004 [P] Baseline: `pytest` (203), `node --test` (6), `npm run build` green; `migrations/versions/` ended at `0005`
- [x] T005 [P] Spec 010 verified as a prerequisite of the frontend phase

## Phase 2: Domain and port

- [x] T006 [P] `backend/care/domain/appointment.py`: `Appointment` entity (`register`, `ensure_start`, `ends_at`, `overlaps`) and the errors `AppointmentNotFound`, `AppointmentConflict`, `InvalidAppointmentStart`. `ensure_duration`/`InvalidDuration` from spec 005 reused; `InvalidAppointmentDuration` discarded as dead code (constitution IV)
- [x] T007 [P] `AppointmentRepository` port (`add`, `get`, `list_for_local`, `list_for_date`, `delete`) in `backend/care/domain/clinic_catalog_repository.py`
- [x] T008 [P] `emit_audit(..., entity_type: str = "patient")` generalized in `backend/care/application/catalog_use_cases.py`; `tests/integration/test_audit_events.py` stays green unchanged
- [x] T009 Verified by grep: `domain/` and `application/` do not import `infrastructure/`, `sqlalchemy`, `pydantic`, or `fastapi`

## Phase 3: Use cases

- [x] T010 `backend/care/application/appointment_use_cases.py` with `add_appointment`, `list_appointments`, `get_appointment`, `delete_appointment`: resolution of the 4 references, inheritance of `procedure_type.duration_minutes`, room **or** worker overlap with `[start, end)` intervals in the use case (never in SQL), and `emit_audit(..., "appointment")` in the 4 operations

## Phase 4: Persistence and migration

- [x] T011 [P] `AppointmentModel` + `appointment_to_model` / `appointment_to_domain` in `backend/care/infrastructure/persistence/models.py`, with `timestamp_to_string`/`string_to_timestamp`, FK `local_id` and `patient_id` `ON DELETE CASCADE`, and index `(local_id, starts_at)`
- [x] T012 [P] `SqlAppointmentRepository` in `backend/care/infrastructure/persistence/clinic_catalog_repository_sql.py` (own repository, does not inherit `SqlLocalScopedRepository`): `add`, `get`, `list_for_local`, `list_for_date` (ISO prefix of the UTC day, sorted by `starts_at`), `delete` → `AppointmentNotFound`
- [x] T013 [P] `migrations/versions/0006_appointments.py` (`down_revision = "0005"`): additive table, 2 cascading FKs, index, `downgrade()` with `drop_index` + `drop_table`. Applied by the `migrate` init container of spec 008; verified in PostgreSQL (`version_num = 0006`)

## Phase 5: HTTP

- [x] T014 [P] `AppointmentCreate` / `AppointmentOut` in `backend/care/infrastructure/http/schemas.py`; `AppointmentOut` without `clinical_record_number`
- [x] T015 [P] Three new `message_id` (`appointment_not_found`, `appointment_conflict`, `invalid_appointment_start`) in both catalogs of `backend/care/infrastructure/http/i18n.py`; `invalid_duration` reused
- [x] T016 [P] Three entries in `ERROR_MESSAGE_IDS` and the `appointment_out(...)` helper in `backend/care/infrastructure/http/app.py`
- [x] T017 `POST`, collection `GET` with `?date=`, `GET` by id, and `DELETE` on `/clinic/locals/{url_name}/appointments`; mutations with `dependencies=[owner]`, reads with `authenticated`
- [x] T018 `test_no_appointment_or_scan_routes_exist` rewritten as `test_appointments_exist_but_scan_and_availability_are_still_absent` in `tests/integration/test_clinic_catalog_api.py`

## Phase 6: Tests

- [x] T019 [P] `tests/unit/test_appointment_overlap.py`: 13 tests with an in-memory adapter and heterogeneous durations 15/45/60/75/90 — adjacent endpoints, containment, same start, same room/different worker, different room/same worker, both different, rejection of naive start, duration 0, offset normalization to UTC, and duration inheritance
- [x] T020 [P] `tests/contract/test_appointment_repository_contract.py`: the same suite against `MemoryAppointments` and `SqlAppointmentRepository` over in-memory SQLite
- [x] T021 [P] `tests/integration/test_appointment_api.py`: 8 tests — roundtrip, catalogued 409 without patient IDs, adjacent appointment allowed, different room and worker, 422 for start/duration, 404 for non-existent reference, 403 for mutation with `Role.WORKER`, `?date=` filter, and scoping by local

## Phase 7: Frontend

- [x] T022 [P] New keys in `en` and `es` of `frontend/src/messages.js` (form, agenda, conflict, `configure.appointments`); parity validated by `node --test`
- [x] T023 [P] `frontend/src/AgendaPanel.jsx` rewritten: no `AGENDA_COUNT` nor `shortcut:`, loads `GET .../appointments?date=<today>` with 401 handling, and rows with `Intl.DateTimeFormat(locale, { timeStyle: "short" })`
- [x] T024 `frontend/src/LocalPanel.jsx`: badge derived from the real count via `on_count`, `url_name` passed to `AgendaPanel`
- [x] T025 [P] `frontend/src/CreateForm.jsx` extended with the `appointments` section: 4 dependent selects (`patients`, `procedure-types`, `workers`, `rooms`) and `datetime-local` → `toISOString()`; the 409 shows `status.appointment_conflict`
- [x] T026 [P] `frontend/src/AppointmentsView.jsx`: loads the 4 collections in parallel, renders the form, and refreshes the agenda after creation
- [x] T027 [P] Route `/clinic/:url_name/appointments` in `frontend/src/routes.jsx` and third option in `frontend/src/ConfigureMenu.jsx`
- [x] T028 `ManagementView.jsx` no longer renders `AgendaPanel` in `patients` (spec 010); the real count lives in `LocalPanel` and in `AppointmentsView`

## Final Phase: Cross-Cutting

- [x] T029 Full `pytest`: **226 passed** (203 baseline + 23 new)
- [x] T030 `npm run build` and `node --test` (6) green; `npm audit --omit=dev` → 0 vulnerabilities
- [x] T031 Images `care-api:v0.3` and `care-web:v0.3` built, published, and applied; `deploy/10-api.yaml`, `deploy/20-web.yaml`, and `deploy/README.md` updated
- [x] T032 End-to-end verification against the deployment's PostgreSQL: 201, 409 with `message_id` without patient data, adjacent appointment allowed, sorted `GET ?date=`, and audit events `entity_type="appointment"` (2 create + 2 read)
- [x] T033 Privacy pass: the 409 contains no `clinical_record_number` nor patient UUIDs; no `console.log` of fields; `AppointmentOut` with no patient data beyond `patient_id`
- [x] T034 Zero new dependencies; no `011a`/`011b` specs; no `PATCH`/`scan`/`availability` routes; `.dockerignore` extended with `**/__pycache__`
- [x] T035 `README.md` documents forms, appointments, overlaps, auditing, and the `shortcut:` of the linear search

## Deviations from the subagent's original breakdown

| Planned | Implemented | Reason |
|---|---|---|
| `Appointment` in `clinic_catalog.py`, 4 errors | `domain/appointment.py`, 3 errors | Own file (hexagonal) and `InvalidDuration` already existed: creating a twin would be dead code |
| Use cases in `catalog_use_cases.py` | `application/appointment_use_cases.py` | Own module, one level of abstraction per function |
| Separate `AppointmentForm.jsx` | `appointments` section in `CreateForm.jsx` | Reuses the spec 010 pattern instead of duplicating `fetch`/401/errors |
| Audit and migration tests in separate files | Covered by `test_appointment_api.py` and live verification of `version_num` | Avoids nearly empty files; the audit count was checked in PostgreSQL |
| `ManagementView` showing `AgendaPanel` in `patients` | `patients` lists real patients (spec 010); agenda in `LocalPanel` and `AppointmentsView` | Spec 010 had already removed `AgendaPanel` from that view |

## Post-release fix: "Back to clinic" link

- [x] T036 Fix the "Back to clinic" link in `AppointmentsView.jsx` (and `ManagementView.jsx`): React Router v7 tags internal `<a>` elements with `data-discover="true"` and intercepts them, changing the URL without re-rendering `Routes` when navigating from a child route back to `/clinic`. Both views now use the project's `Link` helper from `App.jsx`, whose `<a>` carries `data-discover="false"`, forcing a full document navigation. Verified in the browser from `rooms` and `appointments`: `navigated: true` and the clinic home heading renders. `shortcut:` other client-side navigation is unaffected (`Configure → Rooms` still works), but any future link targeting `/clinic` from a child route must use the helper or set `data-discover="false"`.
- [x] T037 Rebuild and publish `care-web:v0.5`; update `deploy/20-web.yaml` and `deploy/README.md`.

## Post-release UI changes (badge removal and Appointments button)

- [x] T036 Remove the count badge from the `Pacientes` button in `frontend/src/LocalPanel.jsx`: the `appointment_count` state, the `on_count` prop of `AgendaPanel`, the `badge.appointments_today` key in both catalogs, the `configure.appointments` key, and the `.count-badge` CSS rule are all gone. The agenda still loads and renders real appointments; only the numeric badge is removed.
- [x] T037 Move the Appointments entry out of `ConfigureMenu` (back to two options: Workers, Rooms) and add a dedicated `Citas` / `Appointments` button directly below `Pacientes` in `LocalPanel`, reusing `.patients-button` and navigating to `/clinic/{url_name}/appointments`.
- [x] T038 Add a `calendar` icon to `frontend/src/Icon.jsx` for the new button.
- [x] T039 `shortcut:` the appointment form keeps `<input type="datetime-local">`. Its display format is decided by the browser UI language, not by the app's locale selector; the native control cannot be restyled from JS/CSS. The user chose to leave it as-is. Times shown in the agenda remain locale-aware via `Intl.DateTimeFormat`.
- [x] T040 Publish `care-web:v0.6`, update `deploy/20-web.yaml` and `deploy/README.md`. Verified in the browser: the two stacked buttons, the two-option Configure menu, the calendar icon, and navigation to `/clinic/centro/appointments`. `npm run build`, 6 `node --test` tests, and 228 `pytest` tests all green.

## Dependencies & Parallelism

- Setup → Domain/port → Use cases → Persistence/HTTP (partially parallel) → Tests → Frontend → Final
- The frontend phase depended on T005 (spec 010) and on the complete backend
- Setup → Foundational → US1 → US2/US3 → US4 → US5 → Final
