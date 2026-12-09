# Tasks: Clinic Local Catalogue

**Input**: plan.md + spec.md from `specs/005-clinic-catalog/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [ ] T001 Create `specs/005-clinic-catalog/` artifacts (spec.md, plan.md, tasks.md)
- [ ] T002 [P] Add the 15 error ids and 8 display keys to both `en` and `es` catalogs in `backend/care/infrastructure/http/i18n.py`

## Phase 2: Foundational (BLOCKS all stories)

- [ ] T003 [P] Add `ResourceCategory` and `WorkerSpecialty` StrEnums plus domain errors and validators in `backend/care/domain/clinic_catalog.py`
- [ ] T004 [P] Add `AuditEvent` DTO and `AuditEventRepository` port in `backend/care/application/ports.py`
- [ ] T005 [P] Add `get_by_id(user_id) -> User | None` to the `UserLookup` port in `backend/care/application/ports.py` and implement it in `backend/care/infrastructure/persistence/user_repository_sql.py`
- [ ] T006 Replace the feature 004 shortcut in `backend/care/infrastructure/http/app.py`: `authenticated_principal` verifies the token subject against an active user via `SqlUserLookup`
- [ ] T007 Add the six ORM models, JSON/dates helpers and mappers in `backend/care/infrastructure/persistence/models.py`
- [ ] T008 [P] Add Alembic migration `migrations/versions/0004_clinic_catalog.py` with six tables, cascading `local_id` FKs, uniqueness constraints and `downgrade`
- [ ] T009 [P] Add `SqlLocalScopedRepository` plus the five concrete repositories and `SqlAuditEventRepository` in `backend/care/infrastructure/persistence/clinic_catalog_repository_sql.py`
- [ ] T010 [P] Add the five local-scoped repository Protocols in `backend/care/domain/clinic_catalog_repository.py`
- [ ] T011 [P] Add the `require_local` guard and the 15 `ERROR_MESSAGE_IDS` mappings in `backend/care/infrastructure/http/app.py`
- [ ] T012 Verify `alembic upgrade head` from `0003` against a real sqlite file and `Base.metadata.create_all` in `tests/conftest.py`

**Checkpoint**: foundation ready; all five entity stories can proceed in parallel

## Phase 3: User Story 1 – Register a pseudonymous patient (P1) 🎯 MVP

**Independent test**: `POST` a patient under a local returns only `id`, `local_id`, `clinical_record_number`, `created_at`; an audit row records the write with no patient value.

- [ ] T013 [P] [US1] Add `Patient` dataclass with `ensure_clinical_record_number` in `backend/care/domain/clinic_catalog.py`
- [ ] T014 [US1] Add patient CRUD use cases emitting exactly one audit event each in `backend/care/application/catalog_use_cases.py`
- [ ] T015 [P] [US1] Add `PatientCreate`, `PatientUpdate`, `PatientOut` in `backend/care/infrastructure/http/schemas.py`
- [ ] T016 [US1] Add the five patient routes in `backend/care/infrastructure/http/app.py`
- [ ] T017 [US1] Unit tests for validators and audit emission per operation in `tests/unit/test_catalog_use_cases.py`
- [ ] T018 [US1] Integration test: no `clinical_record_number` in any response body, URL, error or audit row in `tests/integration/test_audit_events.py`
- [ ] T019 [US1] Privacy verification: assert `Patient` has no name/contact/birth-date field and `AuditEvent` has no value field

## Phase 4: User Story 2 – Manage rooms (P1)

**Independent test**: room CRUD round-trips under one local; invisible from another local; duplicate `code` rejected.

- [ ] T020 [P] [US2] Add `Room` dataclass in `backend/care/domain/clinic_catalog.py`
- [ ] T021 [P] [US2] Add room CRUD use cases in `backend/care/application/catalog_use_cases.py`
- [ ] T022 [P] [US2] Add `RoomCreate`, `RoomUpdate`, `RoomOut` in `backend/care/infrastructure/http/schemas.py`
- [ ] T023 [US2] Add the five room routes in `backend/care/infrastructure/http/app.py`
- [ ] T024 [US2] Contract + integration tests for ordering by `code`, duplicate rejection and cross-local 404 in `tests/contract/test_clinic_catalog_repository_contract.py` and `tests/integration/test_clinic_catalog_api.py`

## Phase 5: User Story 3 – Receive scannable resources (P1)

**Independent test**: `barcode`, `reception_date`, `due_date`, `category` and full `package_info` round-trip; duplicate barcode and inverted dates rejected.

- [ ] T025 [P] [US3] Add `Resource` dataclass with `ensure_package_info` and date validation in `backend/care/domain/clinic_catalog.py`
- [ ] T026 [P] [US3] Add resource CRUD use cases in `backend/care/application/catalog_use_cases.py`
- [ ] T027 [P] [US3] Add `ResourceCreate`, `ResourceUpdate`, `ResourceOut` in `backend/care/infrastructure/http/schemas.py`
- [ ] T028 [US3] Add the five resource routes in `backend/care/infrastructure/http/app.py`
- [ ] T029 [US3] Unit tests for date bounds, non-object `package_info` and `due_date=None` in `tests/unit/test_clinic_catalog.py`
- [ ] T030 [US3] Integration tests for full package-info round-trip and global `barcode_exists` 409 in `tests/integration/test_clinic_catalog_api.py`

## Phase 6: User Story 4 – Maintain workers with a specialty (P1)

**Independent test**: a `DENTIST` worker round-trips; unknown specialty rejected; optional `user_id` stored.

- [ ] T031 [P] [US4] Add `Worker` dataclass with specialty validation in `backend/care/domain/clinic_catalog.py`
- [ ] T032 [P] [US4] Add worker CRUD use cases in `backend/care/application/catalog_use_cases.py`
- [ ] T033 [P] [US4] Add `WorkerCreate`, `WorkerUpdate`, `WorkerOut` in `backend/care/infrastructure/http/schemas.py`
- [ ] T034 [US4] Add the five worker routes in `backend/care/infrastructure/http/app.py`
- [ ] T035 [US4] Unit + integration tests for all four specialty codes, `invalid_specialty`, and `user_id=None` / supplied in `tests/unit/test_clinic_catalog.py` and `tests/integration/test_clinic_catalog_api.py`

## Phase 7: User Story 5 – Define procedure types and their requirements (P1)

**Independent test**: all three requirement lists round-trip; unknown enum codes, non-positive duration and duplicate `code` rejected.

- [ ] T036 [P] [US5] Add `ProcedureType` dataclass with duration and requirement validation in `backend/care/domain/clinic_catalog.py`
- [ ] T037 [P] [US5] Add procedure-type CRUD use cases in `backend/care/application/catalog_use_cases.py`
- [ ] T038 [P] [US5] Add `ProcedureTypeCreate`, `ProcedureTypeUpdate`, `ProcedureTypeOut` in `backend/care/infrastructure/http/schemas.py`
- [ ] T039 [US5] Add the five procedure-type routes in `backend/care/infrastructure/http/app.py`
- [ ] T040 [US5] Unit + integration tests for empty lists, `invalid_duration`, invalid enum codes and `procedure_code_exists` in `tests/unit/test_clinic_catalog.py` and `tests/integration/test_clinic_catalog_api.py`
- [ ] T041 [US5] Assert the OpenAPI schema exposes no appointment, availability or barcode-scan path in `tests/integration/test_clinic_catalog_api.py`

## Phase 8: User Story 6 – Resolve issued tokens against the user store (P1)

**Independent test**: a deactivated user's still-valid token gets 401 on a catalogue route.

- [ ] T042 [US6] Add a deactivation helper fixture in `tests/conftest.py`
- [ ] T043 [US6] Integration test: active token succeeds, deactivated user's non-expired token returns translated 401 `unauthorized` in `tests/integration/test_clinic_catalog_api.py`
- [ ] T044 [US6] Confirm the `shortcut:` comment at `app.py:114` is gone and no email/name appears in logs or errors

## Final Phase: Cross-Cutting

- [ ] T045 Localization pass: zero user-facing strings outside the en/es catalogs; verify every new id resolves in both locales
- [ ] T046 Privacy pass: verify spec.md SC-004, SC-005 and SC-006 end-to-end (no patient identifiers anywhere, erasure takes effect, localized errors)
- [ ] T047 Contract pass: parameterized local-scoping, cascade-on-local-delete and duplicate-key assertions for all five repositories
- [ ] T048 Run every spec.md acceptance scenario end-to-end and the full existing suite green
- [ ] T049 Confirm `pyproject.toml` has no new dependency and migration `0004` upgrades/downgrades cleanly

## Dependencies & Parallelism

- T001 → T002/T003/T004/T005 are independent; T006 depends on T005; T007 → T008/T009/T010; T011 depends on T002
- All Phase 3–7 stories are independent once the Phase 2 checkpoint passes; their `[P]` tasks touch different sections of the same files, so sequence those edits rather than writing concurrently
- Phase 8 depends on T006 and one catalogue route existing (T016)
- Final phase depends on all story phases
- Setup → Foundational → any story phase (stories independent) → Final
