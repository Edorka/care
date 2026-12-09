# Tasks: Singleton Clinic URL and Local URL Names

**Input**: plan.md + spec.md from `specs/006-singleton-clinic-url/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [ ] T001 Create `specs/006-singleton-clinic-url/` artifacts (spec.md, plan.md, tasks.md)
- [ ] T002 [P] Record the baseline test count before URL changes (`pytest -q`)

## Phase 2: Foundational (BLOCKS all stories)

- [ ] T003 [P] Add `slugify`, `EmptyName`-on-empty-slug validation and truncation in `backend/care/domain/clinic.py`
- [ ] T004 Add `url_name: str` to `ClinicLocal`, set it in `register`/`rename`, add `change_url_name` in `backend/care/domain/clinic.py`
- [ ] T005 [P] Add `get_by_url_name` and `url_name_exists` to the `ClinicLocalRepository` Protocol in `backend/care/domain/clinic_repository.py`
- [ ] T006 Add `unique_url_name` collision helper and wire it into `add_local` / `update_local` in `backend/care/application/clinic_use_cases.py`
- [ ] T007 [P] Add `url_name` column and mapper round-trip in `backend/care/infrastructure/persistence/models.py`
- [ ] T008 [P] Implement `get_by_url_name`, `url_name_exists` and `url_name` in `save` in `backend/care/infrastructure/persistence/clinic_repository_sql.py`
- [ ] T009 [P] Add `LocalOut.url_name` and `RegistrationOut.url_name` in `backend/care/infrastructure/http/schemas.py`
- [ ] T010 Add Alembic migration `migrations/versions/0005_local_url_name.py` with nullable column, deterministic Python backfill, non-nullable alter and per-clinic unique constraint
- [ ] T011 Verify `alembic upgrade head` from `0004` with pre-existing locals and `alembic downgrade 0004`

**Checkpoint**: domain, ports, adapter, DTOs and migration ready; URL rewrite can proceed

## Phase 3: User Story 1 – Address the caller's clinic without an id (P1) 🎯 MVP

**Independent test**: `GET/PATCH/DELETE /clinic` operate on the token's clinic; no `/clinics/{id}` path remains.

- [ ] T012 [US1] Simplify `only_owner` to a role-only check in `backend/care/infrastructure/http/app.py`
- [ ] T013 [US1] Replace `GET/PATCH/DELETE /clinics/{clinic_id}` with `GET/PATCH/DELETE /clinic` deriving `clinic_id` from the principal in `backend/care/infrastructure/http/app.py`
- [ ] T014 [US1] Delete `GET /clinics` and `POST /clinics` routes; keep `POST /clinics/register` public in `backend/care/infrastructure/http/app.py`
- [ ] T015 [US1] Update `tests/integration/test_clinic_api.py` and `tests/integration/test_login_api.py` to the singleton URLs
- [ ] T016 [US1] Assert the OpenAPI schema has no `{clinic_id}` path and no `/clinics` path other than `/clinics/register`

## Phase 4: User Story 2 – Auto-generate a local's url_name (P1)

**Independent test**: `Clínica Niños del Sur` yields `clinica-ninos-del-sur`; collisions get `-2`.

- [ ] T017 [P] [US2] Unit tests for `slugify` (accents, punctuation, collapse, empty result, truncation) in `tests/unit/test_clinic.py`
- [ ] T018 [P] [US2] Unit tests for `url_name` on register/rename and `change_url_name` in `tests/unit/test_clinic.py`
- [ ] T019 [US2] Unit tests for collision suffixes and `excluding_id` behaviour in `tests/unit/test_clinic_use_cases.py`
- [ ] T020 [US2] Contract tests for `get_by_url_name` scoping and `url_name_exists` in `tests/contract/test_clinic_repository_contract.py`
- [ ] T021 [US2] Assert `RegistrationOut` and `LocalOut` carry `url_name` in `tests/integration/test_clinic_registration_api.py`

## Phase 5: User Story 3 – Use url_name as the local path segment (P1)

**Independent test**: `/clinic/locals/centro-norte/rooms` creates and lists rooms; UUID segments and other clinics' slugs return 404.

- [ ] T022 [US3] Add `resolve_local(url_name, session, principal)` helper in `backend/care/infrastructure/http/app.py`
- [ ] T023 [US3] Rewrite the five local routes to `/clinic/locals[/{url_name}]` in `backend/care/infrastructure/http/app.py`
- [ ] T024 [US3] Rewrite all 25 catalogue routes to `/clinic/locals/{url_name}/...` passing `local.id` to use cases in `backend/care/infrastructure/http/app.py`
- [ ] T025 [US3] Update `tests/conftest.py` helpers and `tests/integration/test_clinic_catalog_api.py`, `test_audit_events.py`, `test_clinic_registration_api.py` URL strings to slug segments
- [ ] T026 [US3] Integration tests: slug resolution, rename invalidates old slug, UUID segment rejected, cross-clinic slug isolation, catalogue rows still reachable under the new slug
- [ ] T027 [US3] Verify `data migration` backfill in a test that creates locals at `0004` schema then upgrades

## Phase 6: User Story 4 – Error and authorization behaviour is preserved (P1)

**Independent test**: non-owner 403 on mutations / 200 on reads, deactivated user 401, translated errors unchanged.

- [ ] T028 [US4] Integration tests for non-owner mutations and reads under the new URLs in `tests/integration/test_clinic_catalog_api.py`
- [ ] T029 [US4] Re-run the deactivated-user 401 test under the new URLs in `tests/integration/test_clinic_catalog_api.py`
- [ ] T030 [US4] Assert every existing error id still resolves in both catalogs and audit event counts are unchanged in `tests/integration/test_audit_events.py`

## Final Phase: Cross-Cutting

- [ ] T031 Grep for any remaining `/clinics/{` or `clinic_id` in URL strings across `backend/` and `tests/`
- [ ] T032 Localization pass: zero new user-facing strings; all existing ids resolve in en/es
- [ ] T033 Privacy pass: no `clinic_id` or patient value in any URL; audit rows unchanged
- [ ] T034 Run every spec.md acceptance scenario end-to-end and the full suite green
- [ ] T035 Confirm `pyproject.toml` has no new dependency and migration `0005` upgrades/downgrades cleanly

## Dependencies & Parallelism

- T001 → T002/T003/T005/T007/T009 are independent; T004 depends on T003; T006 depends on T004/T005; T008 depends on T005/T007; T010 depends on T007
- Phase 3 depends on the Phase 2 checkpoint; Phase 4 and Phase 5 both depend on T006/T008; Phase 5 depends on Phase 3's `only_owner` change (T012)
- Phase 6 depends on Phase 5; Final phase depends on all story phases
- Setup → Foundational → any story phase → Final
- Tasks marked [P] touch different files and can run together
