# Tasks: Clinic Catalog

**Input**: plan.md + spec.md from `specs/001-clinic-catalog/`
**Prerequisites**: constitution check in plan.md passes ✅

## Phase 1: Setup

- [x] T001 Create layer skeleton per plan.md structure (`backend/care/{domain,application,infrastructure}`)
- [x] T002 [P] Configure packaging + pytest (`pyproject.toml`), .venv with FastAPI, SQLAlchemy, Alembic

## Phase 2: Foundational

- [x] T003 [P] Message catalog with locale fallback (`infrastructure/http/i18n.py`, en/es)
- [x] T004 [P] Engine/session builder with sqlite FK enforcement and DATABASE_URL env (`infrastructure/persistence/database.py`)
- [x] T005 [P] Alembic scaffold + migration 0001 (`alembic.ini`, `migrations/`)

## Phase 3: User Story 1 – Manage clinics (P1) 🎯 MVP

- [x] T006 [P] [US1] `Clinic` entity + validation + ports in `domain/clinic.py`, `domain/clinic_repository.py`
- [x] T007 [US1] Clinic use cases in `application/clinic_use_cases.py`
- [x] T008 [P] [US1] ORM model + mapper in `infrastructure/persistence/models.py`
- [x] T009 [US1] `SqlClinicRepository` adapter in `infrastructure/persistence/clinic_repository_sql.py`
- [x] T010 [US1] Clinic routes + i18n error handlers in `infrastructure/http/app.py`, `schemas.py`
- [x] T011 [US1] Tests: unit (`test_clinic.py`, `test_clinic_use_cases.py`), contract (`test_clinic_repository_contract.py`), integration (`test_clinic_api.py`)

## Phase 4: User Story 2 – Manage locals (P2)

- [x] T012 [P] [US2] `ClinicLocal` entity + `ClinicLocalRepository` port
- [x] T013 [US2] Local use cases scoped to clinic
- [x] T014 [US2] `ClinicLocalModel` + `SqlClinicLocalRepository` with cascade on clinic delete
- [x] T015 [US2] Nested routes `/clinics/{id}/locals[/{local_id}]`
- [x] T016 [US2] Contract + integration tests (cascade, scoping, translated errors)

## Final Phase: Cross-Cutting

- [x] T017 Localization pass: zero authored user-facing strings outside catalogs; structural validation returns codes only
- [x] T018 Privacy pass: no personal data fields, no request data in error payloads (spec Success Criteria)
- [x] T019 Full suite green (33 tests) + migration upgrade/downgrade verified against a real sqlite file

## Dependencies & Parallelism

- T001–T005 → US1 (T006–T011) → US2 (T012–T016) → T017–T019
