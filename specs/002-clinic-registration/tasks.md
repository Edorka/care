# Tasks: Clinic Registration

**Input**: plan.md + spec.md from `specs/002-clinic-registration/`
**Prerequisites**: constitution check in plan.md passes ✅

## Phase 1: Domain

- [x] T001 [P] `Role` enum, `User` entity, validation helpers and errors in `backend/care/domain/user.py`
- [x] T002 [P] Unit tests for registration, normalization, `is_active`, `deactivate`/`reactivate`, timestamp invariant in `tests/unit/test_user.py`

## Phase 2: Application ports and use case

- [x] T003 [P] `PasswordHasher`, `ClinicRegistrationRepository` ports in `backend/care/application/ports.py`
- [x] T004 `register_clinic` use case in `backend/care/application/registration_use_cases.py`
- [x] T005 [P] Unit tests with in-memory fakes for the use case in `tests/unit/test_registration_use_cases.py`

## Phase 3: Persistence adapters

- [x] T006 [P] `UserModel` + mappers in `backend/care/infrastructure/persistence/models.py`
- [x] T007 [P] `ScryptPasswordHasher` in `backend/care/infrastructure/persistence/user_repository_sql.py`
- [x] T008 `SqlClinicRegistrationRepository` (single session, one commit) in `backend/care/infrastructure/persistence/clinic_registration_repository_sql.py`
- [x] T009 [P] Alembic migration `0002_clinic_registration.py` (`users`, unique email, FKs)
- [x] T010 [P] Contract tests: hasher round-trip, user round-trip, unique email, atomic registration rollback in `tests/contract/test_user_repository_contract.py` and `tests/unit/test_password_hasher.py`

## Phase 4: HTTP

- [x] T011 [P] Registration DTOs in `backend/care/infrastructure/http/schemas.py`
- [x] T012 [P] New message ids in `en`/`es` catalogs in `backend/care/infrastructure/http/i18n.py`
- [x] T013 `POST /clinics/register` route + error mappings in `backend/care/infrastructure/http/app.py`
- [x] T014 Integration tests: 201 ids, no secret fields, duplicate-email rollback, translated errors in `tests/integration/test_clinic_registration_api.py`

## Final Phase: Cross-Cutting

- [x] T015 Localization pass: zero authored user-facing strings outside catalogs
- [x] T016 Privacy pass: no email/password/hash in responses, errors or logs
- [x] T017 Full suite green + migration upgrade/downgrade verified against a real sqlite file

## Phase 5: Password policy and confirmation

- [x] T018 [P] `ensure_password` with 12 chars + uppercase + digit + symbol in `backend/care/domain/user.py`
- [x] T019 [P] Updated `invalid_password` text in `backend/care/infrastructure/http/i18n.py` (en/es)
- [x] T020 [P] Update password fixtures across `tests/unit/*`, `tests/contract/*`, `tests/integration/*` and add unit cases for each failing rule
- [x] T021 [P] New catalog ids for rule labels, confirmation field and mismatch in `frontend/src/messages.js` (en/es)
- [x] T022 `password_confirmation` field, live unmet-rule list, mismatch message, disabled submit and a11y attributes in `frontend/src/App.jsx`
- [x] T023 [P] Rule-list styling in `frontend/src/styles.css`
- [x] T024 Full suite green (90 tests) + browser verification of live feedback, mismatch and blocked submit

## Dependencies & Parallelism

- T001–T002 → T003–T005 → T006–T010 → T011–T014 → T015–T017
- T018 → T020; T019 → T024; T021 → T022 → T023 → T024
- `[P]` items within a phase are independent
