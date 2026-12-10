# Implementation Plan: Appointments

**Branch**: `011-appointments` | **Date**: 2026-12-10 | **Spec**: `specs/011-appointments/spec.md`
**Summary**: `Appointment` entity with room/worker overlap validation in the use case, port + SQL adapter with additive `0006` migration, `POST`/`GET`/`DELETE` endpoints under `/clinic/locals/{url_name}/appointments` with mandatory clinical auditing, and replacement of the frontend's `AGENDA_COUNT = 0` with real data plus a create form with four dependent selects. The test barrier that prohibited `appointments` routes is deliberately removed.

## Technical Context

**Language/Version**: Python 3.12 (backend), JavaScript React 19 / JSX (frontend), Node for `node --test`  
**Primary Dependencies**: **none new** — `sqlalchemy`, `alembic`, `pydantic`, `fastapi`, `pytest` and React/Parcel are already in the environment; stdlib `datetime`/`timedelta`/`uuid` and the platform's `Intl.DateTimeFormat` are reused (constitution IV). No `pytz`, `dateutil`, or form library is added: `ensure_duration`, `emit_audit`, `authenticated_get`, `Field`, and `LOCALES` already exist.  
**Storage**: SQLAlchemy + Alembic. Additive migration `migrations/versions/0006_appointments.py` (`down_revision = "0005"`), creating only the `appointments` table. In-memory SQLite (`memory_session_factory()` from `tests/conftest.py`), SQLite file (dev), PostgreSQL 17 (prod). The migration is applied by the `migrate` init container of the `Deployment api` of spec 008 with the same image and `DATABASE_URL`; `deploy/10-api.yaml` is not touched. ORM models only in `infrastructure/` (constitution II).  
**Testing**: `pytest` (`tests/unit/`, `tests/integration/`, `tests/contract/`), `TestClient` + `Base.metadata.create_all` over in-memory SQLite; `node --test frontend/test/helpers.test.mjs` for catalog parity; `npm run build`.  
**Target Platform**: Linux, uvicorn/FastAPI in the spec 008 container; browser with Parcel for the frontend.  
**Constraints**: Art. 9 — every appointment read/write emits `AuditEvent`; no patient identifier in logs/errors/URLs/analytics; `409` with `message_id` only; `starts_at` UTC with timezone; zero new dependencies; no `PATCH`, `scan`, or `availability`.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | **PASS** | Spec Privacy section: inventory with `patient_id`/`starts_at`/`procedure_type_id` as Art. 9 health data, basis **Art. 9(2)(h)**, retention tied to the local and the patient with double `ON DELETE CASCADE`, clinical auditing across the 4 operations via `emit_audit()` + `SqlAuditEventRepository`, Art. 17/20 erasure/portability, and explicit confirmation of zero patient identifiers in logs/errors/URLs/analytics. The `409` uses catalogued `appointment_conflict`, never raw `detail`. See "Privacy Controls Design" below. |
| II. Hexagonal: no inward dependency violations | **PASS** | Layer map below: `domain/` (entity, errors, `AppointmentRepository` port) ← `application/` (4 use cases, reuses `AuditEventRepository`) ← `infrastructure/` (`AppointmentModel`, mappings, `SqlAppointmentRepository`, schemas, routes, migration). No inner layer imports SQLAlchemy, FastAPI, or Pydantic. `tests/contract/` runs the same suite against the in-memory adapter and SQL, proving interchangeability. |
| III. i18n: no hardcoded strings, locale-aware formats | **PASS** | **No new localized text in the model**: the entity stores only UUIDs, a UTC `datetime`, and an integer; times are formatted with `Intl.DateTimeFormat(locale, {timeStyle:"short"})` and the region tag of `LOCALES` (`en-US`/`en-GB`/`es-ES`). The three new `message_id` are added to the `en`/`es` catalogs of `backend/care/infrastructure/http/i18n.py`; new UI keys to `frontend/src/messages.js` with parity in `node --test`. Adding a locale still requires only one new catalog. |
| IV. Brevity: every dependency justified | **PASS** | **Zero new dependencies** (backend and frontend). Stdlib `datetime`/`timedelta` for intervals, platform `Intl` for times, existing `node --test` and `pytest`. `ensure_duration`, `timestamp_to_string`/`string_to_timestamp`, `SqlLocalScopedRepository` as a reference pattern (not inherited: the appointment port needs `list_for_date`), `resolve_local`, `authenticated_get`, and `Field` are reused. No speculative abstractions, no configuration, no flags. |
| V. SDD: spec approved before this plan | **PASS** | `specs/011-appointments/spec.md` drafted before this plan; `tasks.md` is derived from both. The three artifacts coexist in `specs/011-appointments/` (no `011a`/`011b`), respecting the 010 → 011 order. |

## Project Structure

```text
backend/care/
  domain/
    clinic_catalog.py                     (+Appointment, +4 domain errors, +ensure_appointment_start)
    clinic_catalog_repository.py          (+AppointmentRepository Protocol)
  application/
    catalog_use_cases.py                 (+entity_type parametrized in emit_audit)
    appointment_use_cases.py              (+add/list/get/delete_appointment)
    ports.py                             (UNCHANGED — AuditEvent/AuditEventRepository already exist)
  infrastructure/
    persistence/
      models.py                          (+AppointmentModel, +appointment_to_model/_to_domain)
      clinic_catalog_repository_sql.py   (+SqlAppointmentRepository)
    http/
      schemas.py                         (+AppointmentCreate, +AppointmentOut)
      i18n.py                            (+4 message_id in en and es)
      app.py                             (+3 ERROR_MESSAGE_IDS entries, +4 routes, +appointment_out)

migrations/versions/
  0006_appointments.py                   (additive, down_revision="0005")

tests/
  unit/
    test_appointment_use_cases.py        (overlaps with in-memory adapter, heterogeneous durations)
    test_appointment.py                  (entity: UTC, duration, ends_at, errors)
  integration/
    test_appointments_api.py             (201/409/422/404/401/403, ?date=, ordering, 409 privacy)
    test_appointment_audit_events.py     (exact AuditEvent count per operation)
    test_clinic_catalog_api.py           (rewrite test_no_appointment_or_scan_routes_exist)
  contract/
    test_appointment_repository_contract.py  (same suite: memory + SQL)

frontend/src/
  AgendaPanel.jsx                        (-AGENDA_COUNT, -shortcut:, +fetch ?date=, +rows with Intl)
  LocalPanel.jsx                         (-import AGENDA_COUNT, +real count)
  ManagementView.jsx                     (-import AGENDA_COUNT, +real count in section=patients)
  CreateForm.jsx                          (+appointments section: 4 dependent selects + datetime-local → UTC)
  AppointmentsView.jsx                    (load 4 catalogs, form, and agenda refresh)
  messages.js                            (+new keys in en and es)
  App.jsx                                (UNCHANGED — authenticated_get already exists)
  styles.css                             (+minimal list/form rules)
frontend/test/
  helpers.test.mjs                       (+parity of new keys, +time formats per region)
frontend/package.json                    (UNCHANGED)
README.md                                (UNCHANGED in this phase; see Complexity Tracking)
specs/011-appointments/                  (spec.md, plan.md, tasks.md)
```

`application/ports.py`, `frontend/src/App.jsx`, `frontend/package.json`, `deploy/*`, and the HTTP schemas of the existing catalogs are not modified.

## Design

### Domain

`Appointment` is added in `backend/care/domain/appointment.py` as a `@dataclass` with `id`, `local_id`, `patient_id`, `procedure_type_id`, `worker_id`, `room_id`, `starts_at: datetime`, `duration_minutes: int`. `register(...)` applies three validations with early returns: `ensure_start` requires a `datetime` with non-null `tzinfo` and normalizes it to UTC (`astimezone(timezone.utc)`), `ensure_duration` (already existing, reused) requires an integer > 0, and UUIDs are accepted as is (Pydantic already validates them at the HTTP boundary). `ends_at` is a computed property `starts_at + timedelta(minutes=duration_minutes)`; **it is not persisted**.

New errors in `domain/appointment.py`, with no arguments carrying patient data: `AppointmentNotFound`, `AppointmentConflict`, `InvalidAppointmentStart`. `InvalidAppointmentDuration` is discarded: `ensure_duration()` already raises `InvalidDuration` with its `message_id` from spec 005, so creating a twin error would be dead code (constitution IV). `AppointmentNotFound` follows the `PatientNotFound` pattern (it accepts the record id for the adapter, but `app.py` never interpolates it into the response: `localized_error` uses only the `message_id`). `AppointmentConflict` carries no payload.

`AppointmentRepository` is added to `clinic_catalog_repository.py` as a `Protocol` with `add`, `get(local_id, appointment_id)`, `list_for_local(local_id)`, `list_for_date(local_id, day: date)`, `delete(local_id, appointment_id)`. `list_for_date` is justified by the frontend's `?date=` filter and because it bounds the overlap scan to the day; it is not a speculative option.

### Use Cases

The four `*_appointment` live in `application/appointment_use_cases.py`, with the same signature `(repo, events, actor_id, local_id, ...)`. They reuse `emit_audit(events, actor_id, action, entity_id)` **by generalizing its `entity_type`**: today it is fixed to `"patient"`. The minimal change is to add a parameter `entity_type: str = "patient"` to `emit_audit` so appointments emit `entity_type="appointment"` without touching the behavior of the 5 existing calls (spec 005, `test_audit_events.py` still asserts `row.entity_type == "patient"`). No second emitter is created.

`add_appointment` resolves the four references with `patients.get`, `procedures.get`, `workers.get`, `rooms.get` always passing the `local_id` from the route (isolation between locals), takes `duration_minutes` from `procedure.duration_minutes` if the argument is `None`, builds `Appointment.register(...)`, and then queries `repo.list_for_date(local_id, appointment.starts_at.date())` (plus `list_for_local` is not needed: a conflict can only occur within the same day; `shortcut:` an appointment crossing midnight and another on the next day are not compared — see Complexity Tracking). For each existing appointment it checks:

```text
shares_resource = existing.room_id == new.room_id or existing.worker_id == new.worker_id
overlaps = new.starts_at < existing.ends_at and existing.starts_at < new.ends_at
if shares_resource and overlaps: raise AppointmentConflict()
```

Comparison of aware `datetime` in UTC, half-open intervals: `start == previous_end` does not conflict. After validation, `repo.add(appointment)` and an `emit_audit(..., "create", ..., "appointment")`. No `print`, no `logger`, no exception message with IDs.

`list_appointments` returns `repo.list_for_date(...)` and emits one `read` per appointment (like `list_patients`); `get_appointment` emits one; `delete_appointment` emits `delete`. An empty listing emits zero events because there is no access to clinical data.

### Persistence

`AppointmentModel` in `models.py` with `id`/`local_id`/`patient_id`/`procedure_type_id`/`worker_id`/`room_id` as `String(36)`, `starts_at` as `String(40)` (reuses `timestamp_to_string`/`string_to_timestamp`, like `PatientModel.created_at`, so the ISO with offset survives SQLite and PostgreSQL alike), `duration_minutes` as `Integer`, FK `local_id → clinic_locals.id` and `patient_id → patients.id` both `ondelete="CASCADE"`, and `Index("ix_appointments_local_starts", "local_id", "starts_at")`.

`SqlAppointmentRepository` follows the pattern of `SqlLocalScopedRepository` in the `clinic_catalog_repository_sql.py` file but **does not inherit from it**: that helper exposes `list_for_local`/`save` and a fixed `order_by`, while the appointment port needs `list_for_date` and has no `save` (there is no `PATCH`). Inheriting it would force adding branches and exceptions to the shared helper, which is more code and breaks the 5 existing repositories. ~40 own lines with `select(...)`, `session.get`, `commit`, and `_model_or_raise` that raises `AppointmentNotFound`. `list_for_date` filters with `starts_at >= start_of_utc_day` and `< start_of_next_utc_day` over the ISO string (lexicographic order is valid because everything is normalized to UTC with the same format), sorting by `starts_at`.

**Migration `0006`**: only `op.create_table("appointments", ...)` with the two cascading FKs and `op.create_index(...)`; `downgrade()` does `drop_index` + `drop_table`. Additive: it alters no table from 0001–0005, so the `migrate` init container of spec 008 applies it with `alembic upgrade head` without changes to `deploy/10-api.yaml` nor to the image (the Dockerfile already copies `migrations/`).

### HTTP

`AppointmentCreate` with `patient_id: UUID`, `procedure_type_id: UUID`, `worker_id: UUID`, `room_id: UUID`, `starts_at: datetime`, `duration_minutes: int | None = None`. `AppointmentOut` with the 8 entity fields; `starts_at: datetime` (Pydantic serializes ISO with offset), `duration_minutes: int`. No `clinical_record_number`, no embedded `Patient` object.

`ERROR_MESSAGE_IDS` gains 3 entries: `AppointmentNotFound → (404, "appointment_not_found")`, `AppointmentConflict → (409, "appointment_conflict")`, `InvalidAppointmentStart → (422, "invalid_appointment_start")`. The three `message_id` are added to `CATALOGS["en"]` and `CATALOGS["es"]` of `i18n.py` with texts that **do not mention any identifier**. `localized_error` already builds `{"message_id": ..., "detail": translate(...)}`; the `409` never interpolates `str(exc)`. The exceptions of the four referenced entities (`PatientNotFound`, `ProcedureNotFound`, `WorkerNotFound`, `RoomNotFound`) are already mapped to 404 and reused unchanged.

Routes in `app.py`, all with `resolve_local(url_name, session, principal).id`:

| Method | Route | Dependencies | Use case |
|---|---|---|---|
| `POST` | `/clinic/locals/{url_name}/appointments` | `dependencies=[owner]` | `add_appointment` → 201 |
| `GET` | `/clinic/locals/{url_name}/appointments?date=` | `authenticated` | `list_appointments` → 200 |
| `GET` | `/clinic/locals/{url_name}/appointments/{appointment_id}` | `authenticated` | `get_appointment` → 200 |
| `DELETE` | `/clinic/locals/{url_name}/appointments/{appointment_id}` | `dependencies=[owner]` | `delete_appointment` → 204 |

`date: date` as a FastAPI query parameter → `RequestValidationError` → `structural_error` (only `loc`/`type`) when missing or invalid. `appointment_out(...)` is added alongside `patient_out`/`room_out`. There is no `PATCH`.

### Test Barrier

`tests/integration/test_clinic_catalog_api.py::test_no_appointment_or_scan_routes_exist` (line 114) is rewritten, not blindly deleted: it now asserts that `appointments` **is** in `/openapi.json` and that `scan` and `availability` remain absent, with a matching name (`test_appointment_routes_exist_and_scan_routes_do_not`). Spec 011 documents the deliberate reversal of the spec 005 criterion; the plan executes it in T0xx. It is the only change to an existing test.

### Tests

- **Unit** (`tests/unit/test_appointment_use_cases.py`): `InMemoryAppointmentRepository` (dict + list) and doubles of the four catalog repositories. Cases with **explicit durations 15/30/45/60/90** (the 009 seed is uniform at 30 and is not a valid test): endpoint equality, containment in both directions, same `starts_at`, partial overlap, same room/different worker, different room/same worker, different room and different worker without conflict, duration 0, naive `starts_at`. It is verified that `add_appointment` emits exactly one audit event and that a conflict emits none.
- **Contract** (`tests/contract/`): one suite function parametrized over `InMemoryAppointmentRepository` and `SqlAppointmentRepository(session)` with `memory_session_factory()`, checking `add`/`get`/`list_for_date`/`delete`, isolation between locals, and `AppointmentNotFound`.
- **Integration**: `test_appointments_api.py` (201, duration inheritance, explicit duration, 409, 422×2, 404×4, 401, 403 on DELETE, `?date=`, ordering, 23:30+60 appointment on a single day, and that the 409 body contains no `patient_id`, nor `clinical_record_number`, nor appointment UUIDs) and `test_appointment_audit_events.py` (exact counts in `AuditEventModel`, `entity_type == "appointment"`, and that no audit row contains the test `clinical_record_number`).

### Frontend

`AgendaPanel.jsx` now receives `url_name` (already available in `LocalPanel` and in `ManagementView` via `useParams`/`local.url_name`) and does `authenticated_get('/clinic/locals/${encodeURIComponent(url_name)}/appointments?date=...', locale)` with today's date in UTC. The `useEffect` replicates the `ManagementView` pattern: 401 → `clear_tokens()` + `navigate("/login", ...)`, other failure → `status.generic_error`, invalid JSON → same state, with no echo of the body. `AGENDA_COUNT` and its `shortcut:` comment are removed; the count is `appointments.length`. `appointment_count` is exported (or passed by callback) so `LocalPanel` paints the badge and `ManagementView` shows the same number — one single fetch per panel, not three.

The rows show the time with `Intl.DateTimeFormat(locale, {timeStyle: "short"}).format(new Date(appointment.starts_at))` and the procedure; the header text and the empty/error states come from `t(locale, key)`. `shortcut:` the patient name is not shown (there is no endpoint returning it without another audited read); when added, do it with an aggregation that does not expose identifiers.

The `appointments` section of `CreateForm.jsx` reuses the **chained selectors of spec 010** (the `Field` + catalog-loading pattern) for four selects: `GET .../patients`, `/procedure-types`, `/workers`, `/rooms`. Choosing a procedure preloads `duration_minutes`. The `datetime-local` is converted with `new Date(value).toISOString()` (UTC with `Z`) before the POST. A 409 shows the catalogued text of the received `message_id` and preserves the form state; a 201 triggers the `AgendaPanel` refresh. No form or date library is added.

New keys in both catalogs of `messages.js`: `clinic.agenda_loading`, `clinic.appointment_row`, `form.appointment.*` (title and four select labels), `field.duration_minutes`, `action.create_appointment`, `status.appointment_created`, `error.appointment_conflict`, `error.invalid_appointment_start`, `error.invalid_appointment_duration`, `error.appointment_not_found`. `frontend/test/helpers.test.mjs` extends the already-existing parity assertion and adds `Intl.DateTimeFormat` checks with `timeStyle: "short"` for `en-US`, `en-GB`, and `es-ES` over the same UTC time. `App.jsx` (including `authenticated_get`) and `package.json` are not touched.

## Privacy Controls Design

Concretization of the spec's Privacy section:

- **Encryption**: in transit via the HTTPS of the spec 008 ingress; at rest via the PostgreSQL volume of the same deployment. `shortcut:` column-level encryption of `patient_id` remains pending from spec 007 and MUST be resolved before real data; `demo.notice` remains in all protected views.
- **Audit points**: `add_appointment` (1 × `create`), `list_appointments` (N × `read`, N = returned appointments), `get_appointment` (1 × `read`), `delete_appointment` (1 × `delete`). All with `entity_type="appointment"`, `entity_id` = appointment UUID, `actor_id` = `principal.user_id`, `occurred_at` UTC. The already-existing `SqlAuditEventRepository(session)` is used; `emit_audit` only gains the default `entity_type` parameter, without duplicating logic. Events are append-only and store neither `patient_id` as a patient value nor `clinical_record_number`.
- **Domain ↔ persistence mapping**: `AppointmentModel` stores UUIDs in `String(36)` (pseudonyms), a UTC ISO-8601 in `String(40)`, and an integer. There is no free-text column, name, contact, or clinical note. `appointment_to_domain` reconstructs an aware `datetime`; `string_to_timestamp` preserves the offset. What never leaves the clinical service: the `clinical_record_number` (neither in `AppointmentOut`, nor in errors, nor in auditing).
- **Erasure**: FK `patient_id → patients.id ON DELETE CASCADE` and `local_id → clinic_locals.id ON DELETE CASCADE`. `DELETE /patients/{id}` from spec 005 propagates to appointments with no new code; `DELETE /clinic/locals/{url_name}` and `DELETE /clinic` likewise. The frontend does not cache appointments across mounts (`useEffect` with `active = false` cleanup), so a refresh after deletion does not revive data. `AuditEvent` records survive but are pseudonymous (spec 005 criterion).
- **Error surface**: `409 appointment_conflict` → only translated `{"message_id", "detail"}`; the domain `AppointmentConflict` carries no payload and its `str()` is never used. `structural_error` keeps `loc`/`type`. Routes contain only `url_name` (slug) and `appointment_id`. The feature adds no call to `logging`, `print`, or analytics. Integration tests assert the absence of `patient_id` and `clinical_record_number` in all error bodies.
- **Frontend minimization**: `AgendaPanel` renders time and procedure, not patient identifiers; the form sends `patient_id` in the **body** of a `POST` (never in the URL) and does not display it on screen. Backend errors are translated to local keys; the raw body is never rendered.

## i18n Points

- **Backend**: 4 new `message_id` in `CATALOGS["en"]` and `CATALOGS["es"]` of `infrastructure/http/i18n.py`, with texts without identifiers. `resolve_locale` already normalizes `en-GB` → `en`, so the frontend's regional `Accept-Language` requires no changes. `translate` is used as is through `localized_error`.
- **Model**: **zero new localized text**. `Appointment` stores UUIDs, `datetime`, and `int`. The debt of `ProcedureType.name` in Spanish (spec 009 plan) is not extended: the form shows `name` exactly as the existing catalog returns it, without adding strings to the model.
- **Frontend**: all new strings (agenda headers, labels of the 4 selects, duration, submit button, states, texts of the 4 `message_id`) are resolved with `t(locale, key)` in `en`/`es`. Times use `Intl.DateTimeFormat(locale, {timeStyle:"short"})` with the **full region tag** of `LOCALES`; `t()` still resolves text by `LOCALES[locale].text`. `?date=` dates are composed with `toISOString().slice(0, 10)` (data format, not UI text). `badge.appointments_today` already carries the `{count}` placeholder and is reused unchanged. `node --test` verifies parity and that the three regions produce valid and distinct time formats where appropriate. Adding a locale still requires only one entry in `CATALOGS` + `LOCALES`.

## Complexity Tracking

No constitution violation is taken. The known `shortcut:` are documented, in the format agreed by the project:

| `shortcut:` | Limit | When to update |
|---|---|---|
| `shortcut: linear overlap query` — `add_appointment` iterates `list_for_date` and compares in Python; the `(local_id, starts_at)` index bounds the read but the comparison is O(appointments of the day) | It grows with each local's daily agenda and is not atomic: two concurrent POSTs can create an overlap | When appointment volume per local/day justifies it: add the `(local_id, starts_at)` index already included in 0006, plus an exclusion constraint/`SELECT ... FOR UPDATE` or transactional lock in the adapter, and extend the concurrency tests |
| `shortcut: duration_minutes = 30 uniform from the 009 seed does not test heterogeneous durations` | The 301 imported procedures have the same duration, so any test relying on the seed would pass even if the interval calculation were wrong | Already resolved in this feature: unit and integration tests set explicit durations 15/30/45/60/90. Keep that discipline when adding cases |
| `shortcut: no conversion to the clinic's time zone` | `?date=` is the UTC calendar day; a user in `es-ES` may see a locally "tomorrow" appointment in today's tab | When `ClinicLocal` has a `timezone`: convert the filter and the presentation, keeping `starts_at` in UTC |
| `shortcut: conflict only within the same UTC day` | An appointment crossing midnight is not compared with another on the next day, even if their intervals intersect | When appointments crossing midnight with real overlap are allowed: query `list_for_date(day)` and `list_for_date(day+1)` (or a range) in `add_appointment` |
| `shortcut: no deletion FK for room/worker/procedure` | Deleting a room, worker, or procedure leaves orphan appointments referencing them | When appointment editing exists: add the FKs and decide `RESTRICT` vs `CASCADE` for each resource |
| `shortcut: no availability endpoint nor PATCH editing` | Only create, list, read, and delete | When the user asks for it, in its own spec (the rewritten barrier test still prohibits `availability`) |
| Deliberate product-criterion change: the prohibition of `appointments` routes from spec 005 is removed | `test_no_appointment_or_scan_routes_exist` no longer serves its original purpose | Executed in this feature: the test is rewritten to accept `appointments` and keep prohibiting `scan`/`availability`; justified in the spec's "Context and Deliberate Product-Criterion Change" section |
| `emit_audit` gains a default `entity_type` parameter | Generalizes a helper shared by 5 existing spec 005 calls | When a third clinical entity appears: evaluate whether the default remains readable or should be made explicit in all calls |

## Re-check after design

The five principles remain **PASS**. I: auditing is applied to the four operations and the 409 has no identifiers; the generalization of `emit_audit` keeps `entity_type="patient"` by default, so `test_audit_events.py` from spec 005 does not change. II: `domain/` and `application/` still do not import SQLAlchemy/Pydantic/FastAPI; the contract test shows the adapter can be swapped. III: no new localized text in the model, times with `Intl`, and `en`/`es` catalogs with parity. IV: zero new dependencies and zero duplicated helpers; the new frontend components (`AppointmentsView`) and the `appointments` section of `CreateForm` reuse the spec 010 selects. V: spec → plan → tasks in a single `specs/011-appointments/` directory, with 010 declared as a prerequisite of the frontend phase. The `0006` migration is additive and requires no change to the spec 008 deployment.
