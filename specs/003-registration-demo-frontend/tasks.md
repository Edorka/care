# Tasks: Registration Demo Frontend

**Input**: plan.md + spec.md from `specs/003-registration-demo-frontend/`
**Prerequisites**: constitution check in plan.md passes ✅

## Phase 1: Backend CORS

- [x] T001 `allowed_origin_from_env()` with fail-fast guard in `backend/care/infrastructure/http/origins.py`
- [x] T002 `CORSMiddleware` wired into `build_app()` in `backend/care/infrastructure/http/app.py`
- [x] T003 Tests for dev/prod/invalid origin resolution in `tests/unit/test_origins.py`

## Phase 2: Frontend scaffold

- [x] T004 [P] `frontend/package.json` with `react`, `react-dom`, `parcel` and start/build scripts
- [x] T005 [P] `frontend/index.html` with root div and module script
- [x] T006 [P] `.gitignore` entries for `node_modules/`, `dist/`, `.parcel-cache/`, `.env*`

## Phase 3: i18n

- [x] T007 [P] `frontend/src/messages.js` with `en`/`es` catalogs, `t()`, `resolve_locale()`, stored-locale read/write
- [x] T008 [P] `frontend/src/styles.css` with `--color-primary` driven rules and layout

## Phase 4: Registration form

- [x] T009 `frontend/src/index.jsx` ReactDOM root
- [x] T010 `frontend/src/App.jsx` with ordered sections, live color theme, locale select, fetch, status/errors
- [x] T011 Install frontend dependencies with `npm install`

## Phase 5: Cross-Cutting

- [x] T012 Localization pass: zero user-facing strings outside catalogs in `en` and `es`
- [x] T013 Privacy pass: no password in DOM/URL/storage after submit, no logging or analytics
- [x] T014 README "Frontend (demo)" section with run steps, env vars and real-patient-data warning
- [x] T015 Backend suite green (88 tests); frontend build succeeds; browser verification of registration, locale persistence, live color and translated errors

## Dependencies & Parallelism

- T001 → T002 → T003
- T004–T008 independent within their phases
- T009 → T010 → T011 → T012–T015
