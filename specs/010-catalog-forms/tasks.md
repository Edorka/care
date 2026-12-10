# Tasks: Catalog Forms

**Input**: plan.md + spec.md from `specs/010-catalog-forms/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/US3/... (story phases only)

## Phase 1: Setup

- [x] T001 [P] Create `specs/010-catalog-forms/spec.md` with the mandatory Privacy & Data Protection section
- [x] T002 [P] Create `specs/010-catalog-forms/plan.md` with the constitution gate
- [x] T003 [P] Create `specs/010-catalog-forms/tasks.md`
- [x] T004 [P] Record the baseline: `npm run build` (✓) and `node --test frontend/test/helpers.test.mjs` (6 pass) green before touching code

## Phase 2: Foundation (BLOCKS all stories)

- [x] T005 [P] Add the 8 new keys to `CATALOGS.en` and `CATALOGS.es` in `frontend/src/messages.js`
- [x] T006 [P] Add minimal CSS rules for `.create-form`, `select`, and `.item-meta time` in `frontend/src/styles.css`
- [x] T007 [P] Create `frontend/src/CreateForm.jsx` with the `CREATE_FORMS` descriptor, the specialty `select`, and authenticated submission
- [x] T007a [P] Add `authenticated_post(path, locale, body)` to `frontend/src/App.jsx`, sibling of `authenticated_get`, so headers are not duplicated

**Checkpoint**: catalogs, styles, and form ready

## Phase 3: User Story 1 – Registrations from the management views (P1) 🎯 MVP

**Independent test**: create a room, patient, and worker; the list updates without reloading.

- [x] T008 [US1] Extract list loading into `load_items(section, url_name, locale)` in `frontend/src/ManagementView.jsx` via `useCallback`, sharing `401` handling between the `useEffect` and the refresh
- [x] T009 [US1] Integrate `<CreateForm>` in `ManagementView.jsx` with `on_created={load_items}` and `on_status={setStatus}`; the refresh does not overwrite the confirmation message
- [x] T010 [US1] Make `section === "patients"` load `GET .../patients` and list `clinical_record_number` + `created_at` formatted with `Intl.DateTimeFormat(locale, ...)`; remove `AgendaPanel` from this view
- [x] T011 [US1] Verify against the spec 008 deployment: image `care-web:v0.2` built, published, and applied; all three registrations return 201 and all three lists return 1 element each

## Phase 4: User Story 2 – Errors without exposing clinical data (P1)

**Independent test**: 409/403/422/5xx show only cataloged messages; 401 redirects.

- [x] T012 [US2] `CreateForm` never reads `response.json()` on error; converges every failure into `status.create_failed`. Verified: the backend returns `{"message_id":"clinical_record_number_exists","detail":"A patient with that clinical record number already exists"}` on a 409 and that `detail` never reaches the DOM
- [x] T013 [US2] `401` branch with `clear_tokens()` + navigation to `/login` with `state.expired`
- [x] T014 [US2] Verified: zero `console.*` in `frontend/src/`, zero `detail` reads, `clinical_record_number` only in the body and in the authenticated list, never in URLs

## Phase 5: User Story 3 – Localized specialty selector (P2)

**Independent test**: four options with labels in en/en and es/es, the enum is sent.

- [x] T015 [US3] Four options `administrative`/`auxiliar`/`orthodontist`/`dentist` with `t(locale, "specialty.<valor>")`
- [x] T016 [US3] Verified: `POST .../workers` with `"specialty":"dentist"` returns 201; the labels come from the existing catalogs

## Final Phase: Cross-Cutting

- [x] T017 Localization pass: 6 `node --test` tests validate parity and non-empty values; the 8 new keys appear 2 times each (en + es)
- [x] T018 Privacy pass: no `console.log` of fields, no rendered `detail`, no clinical identifiers in URLs or logs
- [x] T019 `npm run build` (✓) and `node --test test/*.mjs` (6 pass) green
- [x] T020 No changes in `backend/`, `migrations/`, `AgendaPanel.jsx`, `LocalPanel.jsx`, `ClinicHome.jsx`, `routes.jsx`; `App.jsx` only receives `authenticated_post`; `deploy/20-web.yaml` and `deploy/README.md` updated to `v0.2` by the rebuild
- [x] T021 `npm audit --omit=dev` → 0 vulnerabilities; no dependency added

## Notes

- During the `care-web:v0.2` rollout a transient 502 was observed; after `rollout status` the site responds 200. A probe from a pod in the `care` namespace itself gets connection refused because `web-only-from-ingress` only allows Traefik — expected behavior of the spec 008 NetworkPolicy.
- `shortcut:` `load_items` also fires on locale change, which reloads the list; this is consistent with the previous `ManagementView` pattern.

## Post-release fix: "Back to clinic" link

- [x] T022 Fix the "Back to clinic" link in `ManagementView.jsx` and `AppointmentsView.jsx`: React Router v7 tags internal `<a>` elements with `data-discover="true"` and intercepts them, changing the URL without re-rendering `Routes` when navigating from a child route back to `/clinic`. Both views now use the project's own `Link` helper from `App.jsx`, whose `<a>` carries `data-discover="false"`, forcing a full document navigation. Verified in the browser from `rooms` and `appointments`: `navigated: true` and the `Sedes` / clinic home heading renders. `shortcut:` other client-side navigations are unaffected (verified `Configure → Rooms` still works), but any future link targeting `/clinic` from a child route must use the helper or set `data-discover="false"`.
- [x] T023 Rebuild and publish `care-web:v0.5`; update `deploy/20-web.yaml` and `deploy/README.md`; `npm run build`, `node --test` (6 pass), `pytest` (226 pass) and `npm audit --omit=dev` all green.

## Dependencies & Parallelism

- T001–T004 are independent; the plan gate must pass before T005
- T005/T006/T007/T007a are parallel; T008 depends on the shape of `CreateForm` (T007)
- T009/T010 depend on T008; T011 depends on T009/T010
- T012/T013 are contained in T007 and verified in T014
- T015/T016 depend on T007
- Final phase depends on all story phases
- Setup → Foundation → stories → Final
