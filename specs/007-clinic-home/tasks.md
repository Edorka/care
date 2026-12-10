# Tasks: Clinic Home View

**Input**: plan.md + spec.md from `specs/007-clinic-home/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [x] T001 Create `specs/007-clinic-home/` with `spec.md`, `plan.md`, `tasks.md` (drafts were held outside the repo during planning and copied in as the final step)
- [x] T002 [P] Add `react-router-dom@^7.18.7` to `frontend/package.json` and run `npm install` to update `frontend/package-lock.json`
- [x] T003 [P] Add the `react-router/dom` Parcel alias to `frontend/package.json` after v7's `exports` subpath failed to resolve; confirm `npm audit --omit=dev` is clean
- [x] T004 [P] Record the baseline: `npm run build` succeeds before any source change

## Phase 2: Foundational (BLOCKS all stories)

- [x] T005 [P] Add ~24 catalog keys to both `en` and `es` in `frontend/src/messages.js`, including `badge.appointments_today` with a `{count}` placeholder and `specialty.*` labels
- [x] T006 [P] Add `Icon.jsx` with four inline SVG glyphs (person, gear, workers, rooms), always `aria-hidden` and `focusable="false"`, in `frontend/src/Icon.jsx`
- [x] T007 [P] Add dashboard-width, panel, menu, badge and empty-state rules to `frontend/src/styles.css`; existing login/register rules untouched
- [x] T008 [P] Add `Shell`'s optional `wide` prop and `authenticated_get` helper in `frontend/src/App.jsx` (additive only; all other exports unchanged)
- [x] T009 [P] Add `routes.jsx` with `AppRoutes`, `RootRedirect`, `ProtectedLayout` and `has_session` in `frontend/src/routes.jsx`
- [x] T010 Replace the pathname switch in `frontend/src/index.jsx` with `<BrowserRouter><AppRoutes /></BrowserRouter>`
- [x] T011 [P] Add `frontend/test/helpers.test.mjs` with `node --test` assertions for catalog key parity, non-empty values, `t` resolution and `Intl.DateTimeFormat` locale divergence
- [x] T012 [P] Update `README.md`: `/login` canonical, `/clinic` post-login home, SPA fallback note for static hosting; demo warning retained

**Checkpoint**: router, guard, catalogs, icons and styles ready

## Phase 3: User Story 1 – Reach the clinic home after signing in (P1) 🎯 MVP

**Independent test**: login navigates to `/clinic`; unauthenticated direct hit redirects to `/login`; reload with refresh token restores the session.

- [x] T013 [US1] Change `frontend/src/Login.jsx` success handling to `useNavigate()` → `/clinic`; show `status.session_expired` from redirect state
- [x] T014 [US1] Change `frontend/src/Register.jsx` success destination from `/` to `/login` and its back link likewise
- [x] T015 [US1] Verify `/`, `/login`, `/register`, `/clinic` and unknown paths resolve per FR-002/FR-003
- [x] T016 [US1] Suppress the noisy `status.session_restored` banner on background refresh in `ProtectedLayout`; errors still redirect with `status.session_expired`

## Phase 4: User Story 2 – One collapsible panel per local (P1)

**Independent test**: three locals → three panels, first expanded, independent toggles, `aria-expanded` correct.

- [x] T017 [P] [US2] Add `ClinicHome.jsx` fetching `GET /clinic/locals`, handling 401, other errors and `status.no_locals`
- [x] T018 [US2] Add `LocalPanel.jsx` with `useId()`, `aria-expanded`/`aria-controls` toggle and `expanded_by_default` first panel
- [x] T019 [US2] Wire `ClinicHome` to render one `LocalPanel` per local in API order
- [x] T020 [US2] Browser verification: collapse/expand toggle updates `aria-expanded` and hides/shows the body

## Phase 5: User Story 3 – Today's agenda and the patients button (P1)

**Independent test**: person icon + catalogued label + `0` badge; agenda panel with `Intl` date and translated empty state; button navigates to `/clinic/:url_name/patients`.

- [x] T021 [P] [US3] Add `AgendaPanel.jsx` with `AGENDA_COUNT = 0`, `Intl.DateTimeFormat(locale, {dateStyle:"full"})`, `clinic.agenda_empty` and the `shortcut:` comment
- [x] T022 [US3] Add the patients button inside `LocalPanel`: `Icon name="person"`, `action.patients` label, count badge with `badge.appointments_today` `aria-label`, `useNavigate` to the patients route
- [x] T023 [US3] Render `AgendaPanel` inside the expanded `LocalPanel` body
- [x] T024 [US3] Browser verification: Spanish locale renders "Pacientes 0 citas hoy" and "miércoles, 9 de diciembre de 2026"

## Phase 6: User Story 4 – Configure dropdown (P1)

**Independent test**: gear button toggles a two-option accessible menu; Escape/outside click/route change close it; options navigate correctly.

- [x] T025 [P] [US4] Add `ConfigureMenu.jsx`: gear trigger with `aria-haspopup`/`aria-expanded`, `role="menu"` with two `role="menuitem"` `Link`s, Escape + outside-click + `useLocation` close, focus return
- [x] T026 [US4] Place `ConfigureMenu` next to the local name in the `LocalPanel` header
- [x] T027 [US4] Browser verification: menu opens with "Trabajadores"/"Salas", Escape closes it, workers option navigates correctly

## Phase 7: User Story 5 – Management views are wired (P2)

**Independent test**: workers/rooms views list real API data; patients view shows the agenda placeholder; all three link back to `/clinic`.

- [x] T028 [P] [US5] Add `ManagementView.jsx` using `useParams()` for `url_name` and a `section` prop; fetch workers/rooms via `authenticated_get` with `encodeURIComponent`, show `placeholder.empty` for empty lists
- [x] T029 [US5] Render `AgendaPanel` for `section="patients"` in `ManagementView`
- [x] T030 [US5] Add catalogued `link.back_to_clinic` to all three sections
- [x] T031 [US5] Register the three `<Route>` elements in `routes.jsx` inside `ProtectedLayout`
- [x] T032 [US5] Browser verification with seeded data: workers list shows "Ana García / Dentista", rooms list shows "R1 / Box 1"

## Phase 8: Regional date formatting (amendment)

- [x] T039 Add `LOCALES` region descriptors, `locale_options()`, `LEGACY_LOCALES` normalization and region-aware `t()`/`browser_locale()` in `frontend/src/messages.js`
- [x] T040 [P] Add `locale.en_us`, `locale.en_gb`, `locale.es_es` labels to both catalogs in `frontend/src/messages.js`
- [x] T041 Add `LocaleProvider` + context-backed `use_locale()` in `frontend/src/App.jsx`; wrap `<BrowserRouter>` in `frontend/src/index.jsx`; render catalogued selector options
- [x] T042 [P] Extend `frontend/test/helpers.test.mjs` with region-descriptor, `t`-through-descriptor and en-US/en-GB date-ordering assertions
- [x] T043 Browser verification: `en-US` → "Wednesday, December 9, 2026", `en-GB` → "Wednesday, 9 December 2026", `es-ES` → "miércoles, 9 de diciembre de 2026"; switching updates every view in one render
- [x] T044 Amend `spec.md` FR-017a–d / SC-006 / Assumptions and `plan.md` i18n sections to describe the region model

## Final Phase: Cross-Cutting

- [x] T033 Localization pass: `node --test` enforces en/es key parity and regional divergence; all new visible strings resolve through `t(locale, key)`
- [x] T034 Privacy pass: no patient endpoint is called; no `clinical_record_number` or patient UUID in any URL, DOM text, log or error
- [x] T035 Accessibility pass: `aria-expanded`, `aria-controls`, `aria-haspopup`, `role="menu"/"menuitem"`, focus return, `aria-hidden` icons, `aria-label` badge
- [x] T036 End-to-end browser verification of all routes, login redirect, session expiry, locale switching and SPA fallback on direct hits
- [x] T037 `node --test frontend/test/helpers.test.mjs` (4 passing) and `npm run build` both succeed; `npm audit --omit=dev` reports 0 vulnerabilities
- [x] T038 Confirm no file under `backend/` was modified and no dependency other than `react-router-dom` was added

## Dependencies & Parallelism

- T001 → T002/T003/T004/T005/T006/T007/T008/T011/T012 are independent; T009 depends on T008; T010 depends on T009
- Phase 3 depends on the Phase 2 checkpoint; Phases 4/5/6 depend on Phase 3; Phase 7 depends on Phase 6's routes and Phase 5's `AgendaPanel`
- Phase 8 depends on T005/T008/T011 (catalogs, `App.jsx`, tests) and was applied as an amendment after the initial implementation
- Final phase depends on all story phases and Phase 8
- Setup → Foundational → any story phase → Final
- Tasks marked [P] touch different files and can run together
