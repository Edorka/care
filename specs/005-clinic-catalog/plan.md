# Implementation Plan: Clinic Local Catalogue

**Branch**: `005-clinic-catalog` | **Date**: 2026-12-09 | **Spec**: specs/005-clinic-catalog/spec.md
**Summary**: Five local-scoped catalogue entities (pseudonymous Patient, Room, scannable Resource, ProcedureType with static requirements, Worker with specialty enum), their CRUD endpoints, an append-only clinical audit trail, and resolution of the feature 004 token shortcut. No appointments, no availability engine, no frontend, no new dependencies.

## Technical Context

**Language/Version**: Python 3.12+ (stdlib `date`, `json`, `enum.StrEnum`)  
**Primary Dependencies**: existing FastAPI, Pydantic, SQLAlchemy 2, Alembic, pytest, httpx, PyJWT. **No new dependency** — `package_info` uses SQLAlchemy `JSON` where available and an ISO-serialized `Text` column for SQLite/PostgreSQL parity (see Design Decisions), `audit_events` is a plain table, and the token check reuses `UserLookup`. Adding `cryptography` is unnecessary because this feature stores no identifying patient data (spec Privacy section).  
**Storage**: SQLAlchemy + Alembic migration `0004` (six tables: `patients`, `rooms`, `resources`, `procedure_types`, `workers`, `audit_events`); SQLite in-memory (tests), SQLite file (development), PostgreSQL (production). ORM models live only in `infrastructure/` (constitution II). UUIDs as `String(36)`, dates as `String(10)` ISO, timestamps as ISO strings, enums as code strings, consistent with features 001–004.  
**Testing**: pytest; schema built via `Base.metadata.create_all` in `tests/conftest.py`; migration verified against a real sqlite file with `alembic upgrade head`.  
**Target Platform**: Linux server, uvicorn.  
**Constraints**: GDPR Art. 9 — no patient value in URLs, logs, errors or audit payloads; every clinical read/write emits one audit event; every authenticated request re-verifies the user; no dependency additions.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy section inventories every field; patients are pseudonymous (data minimization); FR-013/FR-014 mandate audit events on all clinical reads/writes with no patient values; FR-015 resolves the 004 shortcut so erasure/deactivation takes effect immediately; erasure = cascade delete; HTTPS in transit already required by README production config; encryption-at-rest shortcut documented with upgrade condition |
| II. Hexagonal: no inward dependency violations | PASS | `domain/clinic_catalog.py` imports stdlib only; `domain/clinic_catalog_repository.py` defines Protocols; `application/` holds use cases + `AuditEventRepository` port and reuses `UserLookup`; `infrastructure/` owns SQL models, mappers, repos, FastAPI routes, Pydantic DTOs and catalogs. No SQLAlchemy/FastAPI import inside domain or application |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | 15 new stable `message_id`s in both `en` and `es` catalogs; specialty/category codes stored, never localized text; no user-facing string in Python code; dates stored as ISO and returned as ISO strings (no locale-dependent parsing in the backend) |
| IV. Brevity: every dependency justified | PASS | zero new dependencies; `required_equipment` is a list of strings instead of a sixth entity; `package_info` is opaque JSON instead of a typed schema; five repositories share one local-scoping helper; no abstraction for a future availability engine |
| V. SDD: spec approved before this plan | PASS | specs/005-clinic-catalog/spec.md approved; tasks derived from it |

## Project Structure

```text
backend/care/
  domain/
    clinic_catalog.py                 (+Patient, Room, Resource, ProcedureType, Worker,
                                       ResourceCategory, WorkerSpecialty, errors, validators)
    clinic_catalog_repository.py      (+5 Protocols, local-scoped)
  application/
    ports.py                          (+AuditEventRepository, +AuditEvent DTO)
    catalog_use_cases.py              (+CRUD functions per entity, +audit emission)
  infrastructure/
    persistence/
      models.py                       (+6 models, +10 mappers, +json helpers)
      clinic_catalog_repository_sql.py (+5 SQL repos + SqlAuditEventRepository)
      user_repository_sql.py          (unchanged; SqlUserLookup reused)
    http/
      app.py                          (+20 routes, +15 error mappings,
                                       +authenticated_principal user check,
                                       +local ownership guard)
      schemas.py                      (+Create/Update/Out DTOs per entity)
      i18n.py                         (+15 ids in en and es)
migrations/versions/
  0004_clinic_catalog.py

tests/
  conftest.py                         (+deactivation fixture helper)
  unit/
    test_clinic_catalog.py            (validators, enums, entity invariants)
    test_catalog_use_cases.py         (fake repos, audit emission per operation)
  contract/
    test_clinic_catalog_repository_contract.py  (local scoping, cascade, duplicates)
  integration/
    test_clinic_catalog_api.py        (CRUD, 404 scoping, translated errors,
                                       401 after deactivation, OpenAPI has no appointments)
    test_audit_events.py              (audit rows contain no patient values)
```

## Design Decisions

**Local scoping.** Every route is `/clinics/{clinic_id}/locals/{local_id}/<collection>[/{entity_id}]`. A single `require_local(clinic_id, local_id)` helper in `app.py` uses `SqlClinicLocalRepository.get(clinic_id, local_id)` and raises `LocalNotFound`. Each repository method then also filters by `local_id`, so a forged `local_id` cannot reach another local's rows even if the guard were skipped. Returning `*_not_found` on mismatch avoids leaking existence across locals (same pattern as `SqlClinicLocalRepository._model_or_raise`).

**Shared repository base.** `SqlLocalScopedRepository` in `clinic_catalog_repository_sql.py` holds the session, the model class, the mapper pair and the five generic methods (`add`, `get`, `list_for_local`, `save`, `delete`), with `get`/`save`/`delete` comparing `model.local_id` before acting. The five concrete repositories are thin subclasses declaring model + mapper + not-found error. This is ~30 lines shared instead of ~30 lines duplicated five times; it is not a speculative abstraction because five ports consume it today.

**Dates.** `reception_date` and `due_date` are `datetime.date` in the domain, stored as `String(10)` ISO (`date.isoformat()` / `date.fromisoformat()`), matching the existing `timestamp_to_string` / `string_to_timestamp` helpers already in `models.py`. No `Date` column: the existing codebase deliberately stores temporal values as strings for SQLite/PostgreSQL parity, and this avoids a new type mapping. `due_date < reception_date` raises `InvalidResourceDates` in `Resource.register` and `change_due_date`.

**`package_info`.** Domain type `dict`, validated to be a JSON object (not a list/scalar) by `ensure_package_info`. Persisted as a `Text` column holding `json.dumps(..., sort_keys=True, ensure_ascii=False)`, read back with `json.loads`. Using `Text` instead of SQLAlchemy `JSON` keeps SQLite and PostgreSQL behaviour identical and avoids a per-dialect type decision; no query ever filters inside the JSON, so no JSON index is needed. Values are never logged or echoed in errors.

**Enums.** `ResourceCategory(StrEnum)` and `WorkerSpecialty(StrEnum)` in `domain/clinic_catalog.py`. `ProcedureType.register` validates every entry with `ResourceCategory(value)` / `WorkerSpecialty(value)`, raising `InvalidResourceCategory` / `InvalidSpecialty` on `ValueError`. Stored as `Text` columns of comma-free code strings; lists are serialized as JSON text. Display labels are catalog keys `specialty.<code>` / `category.<code>` in `i18n.py`, resolved only at presentation — this feature adds them so adding a locale needs no code change.

**Procedure requirements are static.** `required_specialties`, `required_resource_categories` and `required_equipment` are plain lists on the entity. No availability computation, no slot query, no resource booking state. Feature 006 owns that logic.

**Worker `user_id`.** Nullable `String(36)` column, no `ForeignKey` to `users.id` in this feature — the spec explicitly permits a link to a user that does not exist yet, and a FK would reject it. No endpoint creates users. Recorded in Complexity Tracking as a deliberate exception to brevity.

**Audit events.** `AuditEvent` is an application DTO (`actor_id: UUID`, `action: str`, `entity_type: str`, `entity_id: UUID`, `occurred_at: datetime`) and `AuditEventRepository.add(event)` is the port. `SqlAuditEventRepository` appends a row and commits; there is no `update` or `delete` in the port. `catalog_use_cases.py` patient functions take the audit port and call `add` once per operation, including `list_patients` (a read of clinical data) and `get_patient`. Calls happen after the repository operation succeeds, so a failed read does not produce a misleading audit row. The port lives in `application/` because the use cases are its consumers (constitution II). Audit rows never carry `clinical_record_number`.

**Audit commit boundary.** Each use case calls the catalogue repository first (which commits) and then `SqlAuditEventRepository.add`, which commits its own row on the same request-scoped `Session`. Both writes are therefore durable. A failed catalogue write raises before the audit call, so no misleading audit row is produced for a failed operation; a failed audit commit would surface as a request error rather than silently losing the record. No unit-of-work abstraction is introduced.

**Per-request user verification.** `authenticated_principal` in `app.py` becomes `authenticated_principal(request, session=session_dependency)`: after `tokens.verify(...)` it calls `SqlUserLookup(session).get_by_id(principal.user_id)` and raises `Unauthorized` when the user is missing or `not user.is_active`. `UserLookup` gains `get_by_id(user_id) -> User | None`. This deletes the `shortcut:` comment at `app.py:114`. Login/refresh/register stay public. Route signatures gain one `Session` dependency, which FastAPI resolves from the existing `session_dependency`.

**Errors.** Fifteen new `ERROR_MESSAGE_IDS` entries, all mapped 404 or 422, all through `localized_error`. `barcode_exists`, `room_code_exists`, `procedure_code_exists`, `clinical_record_number_exists` map to 409. Structural validation still returns `loc`/`type` only, so no submitted value leaks.

**Migration `0004`.** Six `op.create_table` calls, `local_id` as `String(36)` with `ForeignKey("clinic_locals.id", ondelete="CASCADE")`, `UniqueConstraint("local_id", "code")` on rooms and procedure_types, `UniqueConstraint("local_id", "clinical_record_number")` on patients, global `UniqueConstraint("barcode")` on resources, and `PrimaryKeyConstraint("id")` on audit_events. `downgrade` drops in reverse order. No backfill — all tables are new.

**Tests.** `tests/contract/test_clinic_catalog_repository_contract.py` runs the same scoping/cascade/duplicate assertions against every repository (parameterized), reusing `session_factory` from `conftest.py`. Integration tests reuse `auth_client` and register a second clinic to prove cross-clinic invisibility. A deactivation test calls `SqlUserRepository`-equivalent save on the user row then reuses the old token. No real patient data in fixtures — opaque codes only.

## Privacy Controls Design

Patients hold only `clinical_record_number` plus `created_at`; no identifying field exists, so there is nothing to encrypt at rest in this feature. The number never appears in a URL (only the UUID `id` does), never in an error body, and never in an audit row — the audit port's DTO has no field that could hold it. Every patient create/list/get/update/delete emits exactly one `AuditEvent` with the token's `sub` as `actor_id`; the audit table is append-only with no ORM update path. Reads are logged as `read`, writes as `create`/`update`/`delete`. Erasure is a cascade delete of the patient row; audit rows survive but are non-identifying. `package_info` is validated as a JSON object and is never used as a channel for patient data; no code path copies a patient value into a resource. The feature 004 `shortcut:` is removed: a deactivated or erased user's token now fails the per-request `UserLookup` check, closing the window in which an erased staff member could read clinical data. Production keeps the existing HTTPS-only origin requirement. `shortcut:` field-level encryption at rest with an environment-provided key is mandatory before feature 006 adds patient names or contact data; the demo frontend warning is not a technical control.

## i18n Points

Backend catalog additions in both `en` and `es`: `patient_not_found`, `room_not_found`, `resource_not_found`, `procedure_not_found`, `worker_not_found`, `invalid_clinical_record_number`, `clinical_record_number_exists`, `room_code_exists`, `procedure_code_exists`, `barcode_exists`, `invalid_resource_dates`, `invalid_resource_category`, `invalid_specialty`, `invalid_duration`, `invalid_package_info`, plus display keys `specialty.administrative`, `specialty.auxiliar`, `specialty.orthodontist`, `specialty.dentist`, `category.consumable`, `category.instrument`, `category.equipment`, `category.material`. No Python file contains an authored user-facing string. Dates are stored and returned as ISO strings; locale-aware formatting is a presentation concern and no new locale requires a code change.

## Complexity Tracking (only if a constitution violation is taken)

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Nullable `Worker.user_id` with no consumer in this feature (constitution IV: no speculative fields) | User explicitly requested an optional link so staff accounts can be attached later without a migration | A `Worker` without the column would need a migration in feature 006; a `ForeignKey` to `users` would reject the currently permitted "no account yet" case |
| `SqlLocalScopedRepository` base class | Five ports need identical local-scoped CRUD; duplication would be ~5× the code | Copy-pasting the five methods into each repository (longer diff, five places for the scoping bug to diverge) |
| Per-request `SqlUserLookup.get_by_id` on every authenticated route | Constitution I requires erasure/deactivation to take effect immediately once clinical data exists | Carrying the 004 shortcut forward would let an erased user keep reading patient records until token expiry |
| `AuditEventRepository` port + adapter | Constitution I mandates an audit record for every clinical access | Logging to stdout would put clinical access metadata outside the transactional boundary and is explicitly barred by "no patient data in logs" |

## Constitution Check (re-check after design)

All five principles still PASS. Layer direction holds: `domain/clinic_catalog.py` imports only `dataclasses`, `datetime`, `enum`, `json`, `re`, `uuid`; `application/` imports domain plus `typing`; `infrastructure/` imports both plus SQLAlchemy/FastAPI/Pydantic. No hardcoded user-facing strings — 15 error ids and 8 display keys are in `en` and `es`. Zero new dependencies. Every patient operation emits one audit event with no patient value. The 004 shortcut is deleted rather than extended. Spec approved before design; tasks derived from it. `shortcut:` encryption at rest is explicitly scoped to feature 006 and recorded in the spec, not silently omitted.
