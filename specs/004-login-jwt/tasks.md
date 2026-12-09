# Tasks: Login and JWT Authorization

**Input**: plan.md + spec.md from `specs/004-login-jwt/`
**Prerequisites**: constitution check in plan.md passes ✅

## Phase 1: Setup

- [x] T001 Add `PyJWT` to `[project] dependencies` in `pyproject.toml` and install it into `.venv`
- [x] T002 [P] Add the four backend error ids to `en`/`es` catalogs in `backend/care/infrastructure/http/i18n.py`

## Phase 2: Domain

- [x] T003 [P] `InvalidCredentials`, `InvalidToken`, `Forbidden` in `backend/care/domain/user.py`
- [x] T004 [P] `InvalidAddress`, `ensure_address`, `ClinicLocal.address`, `change_address` in `backend/care/domain/clinic.py`
- [x] T005 [P] Unit tests for address normalization and domain errors in `tests/unit/test_clinic.py`

## Phase 3: Application ports and use cases

- [x] T006 [P] `UserLookup`, `TokenService`, `Principal` in `backend/care/application/ports.py`
- [x] T007 `login`, `refresh` in `backend/care/application/login_use_cases.py`
- [x] T008 [P] Address argument on `add_local` / `update_local` in `backend/care/application/clinic_use_cases.py`
- [x] T009 [P] Unit tests with in-memory fakes: success, uniform failure, inactive user, refresh in `tests/unit/test_login_use_cases.py`

## Phase 4: Infrastructure adapters

- [x] T010 [P] `PyJwtTokenService`, `jwt_settings_from_env` in `backend/care/infrastructure/auth/jwt.py` (+ `__init__.py`)
- [x] T011 [P] `SqlUserLookup` in `backend/care/infrastructure/persistence/user_repository_sql.py`
- [x] T012 [P] `address` column and mappers in `backend/care/infrastructure/persistence/models.py`
- [x] T013 [P] `address` in `SqlClinicLocalRepository.save` and `local_to_model` in `backend/care/infrastructure/persistence/clinic_repository_sql.py`
- [x] T014 [P] Alembic migration `0003_local_address.py` (nullable `String(200)`, no backfill)
- [x] T015 [P] Contract tests: lookup by normalized email, missing user, address round-trip, wrong secret, expired token, wrong `typ` in `tests/contract/test_user_repository_contract.py` and `tests/unit/test_login_use_cases.py`

## Phase 5: HTTP

- [x] T016 [P] `LoginIn`, `RefreshIn`, `TokenOut`, `address` on local DTOs in `backend/care/infrastructure/http/schemas.py`
- [x] T017 `build_app(..., tokens)` with global auth, `/login`, `/refresh`, `only_owner` on all mutations, error mappings in `backend/care/infrastructure/http/app.py`
- [x] T018 [P] `CARE_JWT_SECRET` fixture, `auth_headers`, `auth_client` in `tests/conftest.py`
- [x] T019 Integration tests for login, refresh, 401/403, IDOR, uniform errors in `tests/integration/test_login_api.py`
- [x] T020 Update `tests/integration/test_clinic_api.py` and `tests/integration/test_clinic_registration_api.py` for auth fixtures and `address`

## Phase 6: Frontend

- [x] T021 [P] New catalog ids in `en`/`es` in `frontend/src/messages.js`
- [x] T022 [P] Shared shell (`Field`, `Header`, `Notice`, `Status`, locale hook) extracted to `frontend/src/App.jsx`
- [x] T023 `frontend/src/Login.jsx` with `/login`, in-memory access token, `localStorage` refresh token, refresh-on-reload
- [x] T024 `frontend/src/Register.jsx` with the existing form plus `address` and a link back to `/`
- [x] T025 [P] Single HTML entry with pathname-based view selection in `frontend/src/index.jsx`; `frontend/package.json` reverted to one entry
- [x] T026 [P] Link styling in `frontend/src/styles.css`

## Final Phase: Cross-Cutting

- [x] T027 Localization pass: zero authored user-facing strings outside catalogs
- [x] T028 Privacy pass: no email, password, hash or token in responses, errors, logs or URLs
- [x] T029 `README.md`: `CARE_JWT_SECRET`, new `/` and `/register` views, `CARE_API_URL` as base URL
- [x] T030 Full suite green (123 tests) + `alembic upgrade head` verified against a real sqlite file

## Dependencies & Parallelism

- T001 → T010 → T017; T003/T004 → T006 → T007 → T017
- T012 → T013/T014 → T020; T018 → T019/T020
- T021 → T022 → T023/T024 → T025 → T030
- `[P]` items within a phase are independent
