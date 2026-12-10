# Feature Specification: Clinic Home View

**Feature Branch**: `007-clinic-home`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: A clinic home view at `/clinic` showing a collapsible panel for each local, each with a panel for today's agenda; a person-icon button labelled "patients" carrying the number of appointments for today; and next to each local name a gear-icon dropdown labelled "configure" offering "workers" and "rooms" with their icons.

## User Stories

### User Story 1 – Reach the clinic home after signing in (Priority: P1)

An authenticated user lands on `/clinic` after login, and an unauthenticated visitor is redirected to `/login`.

**Why this priority**: every other story is unreachable until the route and session guard exist.

**Independent Test**: a successful login navigates to `/clinic`; a direct hit to `/clinic` without a valid session redirects to `/login`; a reload with a stored refresh token restores the session and stays on `/clinic`.

**Acceptance Scenarios**:

1. **Given** valid credentials on `/login`, **When** submitted, **Then** the browser navigates to `/clinic`.
2. **Given** no access token and no stored refresh token, **When** `/clinic` is opened directly, **Then** the browser is redirected to `/login`.
3. **Given** a stored refresh token, **When** `/clinic` is reloaded, **Then** `POST /refresh` restores the session and the clinic home renders without another login.
4. **Given** a failed refresh, **Then** tokens are cleared, a translated `status.refresh_failed` is shown and the browser redirects to `/login`.
5. **Given** `/`, **Then** it redirects to `/clinic` when a session exists and to `/login` otherwise.
6. **Given** `/login`, **Then** the sign-in form is always reachable, even with a stored refresh token.
7. **Given** `/register`, **Then** the existing registration form still renders unchanged and successful registration still navigates to `/login`.
8. **Given** any unknown path, **Then** the browser is redirected to `/`.

### User Story 2 – One collapsible panel per local (Priority: P1)

The clinic home lists every local of the caller's clinic as a collapsible panel, with the first expanded.

**Why this priority**: it is the primary layout the requested controls live inside.

**Independent Test**: with three locals, three panels render, the first is expanded, the others collapsed, and each toggle changes only its own panel.

**Acceptance Scenarios**:

1. **Given** `GET /clinic/locals` returns locals, **When** the home renders, **Then** one panel per local appears, in the API's order, showing the local `name`.
2. **Given** three locals, **Then** the first panel is expanded and the remaining two collapsed by default.
3. **Given** a collapsed panel, **When** its header button is activated, **Then** it expands and `aria-expanded` becomes `true`; activating again collapses it.
4. **Given** an expanded first panel, **When** a second panel is expanded, **Then** the first stays expanded; panels are independent.
5. **Given** no locals, **Then** a translated `status.no_locals` empty state is shown instead of panels.
6. **Given** `GET /clinic/locals` returns 401, **Then** tokens are cleared and the browser redirects to `/login`.
7. **Given** any other failure, **Then** the translated `status.generic_error` is shown and no raw error body is rendered.

### User Story 3 – Today's agenda and the patients button (Priority: P1)

Each expanded local panel contains an agenda panel for today and a person-icon button labelled "patients" showing the number of appointments for today.

**Why this priority**: it is the information the home view exists to surface.

**Independent Test**: the button shows a person icon, a catalogued "patients" label and a count badge; the agenda panel shows today's date and a translated empty state; activation navigates to the patients view.

**Acceptance Scenarios**:

1. **Given** an expanded panel, **Then** an agenda panel is visible with the locale-formatted today's date and a translated `clinic.agenda_empty` message.
2. **Given** no appointment backend yet, **Then** the patients button shows a count of `0` and the agenda list is empty; no fabricated rows appear.
3. **Given** the patients button, **Then** it renders a person icon (`aria-hidden`), the catalogued `action.patients` label and a count badge with a catalogued `aria-label`.
4. **Given** the patients button, **When** activated, **Then** the browser navigates to `/clinic/{url_name}/patients`.
5. **Given** the patients view, **Then** it shows a catalogued heading, the locale-formatted today's date, the same `0` count and the translated empty state.
6. **Given** any visible date, **Then** it is formatted with `Intl.DateTimeFormat(locale)` using a full BCP-47 region tag, never string concatenation. An `en-GB` user sees `Wednesday, 9 December 2026`; an `en-US` user sees `Wednesday, December 9, 2026`; an `es-ES` user sees `miércoles, 9 de diciembre de 2026`.
7. **Given** the count, **Then** it is an aggregate with no patient identifier behind it and no patient value appears in any URL, log or error.

### User Story 4 – Configure dropdown (Priority: P1)

Next to each local name, a gear-icon button labelled "configure" opens a menu with "workers" and "rooms" options, each with its icon.

**Why this priority**: it is the navigation into the management views that arrive in the next specs.

**Independent Test**: the gear button toggles a two-option menu; Escape and outside click close it; each option navigates to its route.

**Acceptance Scenarios**:

1. **Given** a local panel header, **Then** a gear-icon button with the catalogued `action.configure` label sits next to the local name.
2. **Given** the button, **When** activated, **Then** a menu opens with exactly two options: `configure.workers` and `configure.rooms`, each with its own icon and catalogued label.
3. **Given** an open menu, **When** Escape is pressed or a click occurs outside it, **Then** it closes and focus returns to the trigger.
4. **Given** an open menu, **Then** the trigger has `aria-expanded="true"` and `aria-haspopup="menu"`, the menu has `role="menu"` and its options have `role="menuitem"`.
5. **Given** the workers option, **When** activated, **Then** the browser navigates to `/clinic/{url_name}/workers`.
6. **Given** the rooms option, **When** activated, **Then** the browser navigates to `/clinic/{url_name}/rooms`.
7. **Given** a `url_name` from the local, **Then** it is used as the route parameter; no UUID is placed in the URL.

### User Story 5 – Management views are wired, not dead (Priority: P2)

The workers, rooms and patients routes render catalogued views that fetch their existing endpoints or show the placeholder empty state.

**Why this priority**: visible controls must not lead nowhere.

**Independent Test**: `/clinic/centro/workers` lists the local's workers; `/clinic/centro/rooms` lists its rooms; `/clinic/centro/patients` shows the agenda placeholder.

**Acceptance Scenarios**:

1. **Given** `/clinic/{url_name}/workers`, **Then** `GET /clinic/locals/{url_name}/workers` is called and each worker's name and catalogued specialty label are listed.
2. **Given** `/clinic/{url_name}/rooms`, **Then** `GET /clinic/locals/{url_name}/rooms` is called and each room's code and name are listed.
3. **Given** an empty list, **Then** the translated `placeholder.empty` state is shown.
4. **Given** any of the three views, **Then** a catalogued back link returns to `/clinic`.
5. **Given** any visible text, **Then** it resolves from the en/es catalogs.
6. **Given** the demo frontend, **Then** the `demo.notice` warning remains visible on every protected view.

## Edge Cases

- Appointments do not exist in the backend yet; the count is a constant `0` and the agenda list is empty, both behind catalogued keys so a later spec swaps in real data without touching the layout.
- `url_name` is a business-name slug from spec 006; it is safe in a URL and is not a patient identifier.
- A local whose `url_name` changes after a rename makes its old management URL return a translated not-found state from the API; the home view re-fetches locals on mount so it always shows current slugs.
- `GET /clinic/locals` returns `LocalOut` including `id`, `clinic_id`, `name`, `telephone`, `url_name`, `address`; only `name` and `url_name` are rendered on the home view.
- Network failures, malformed JSON and non-2xx responses all converge on `status.generic_error`; no error body is echoed verbatim.
- The locale selector remains available on every protected view through the shared `Shell`.
- Collapse state is component-local and resets on reload; it is not persisted.
- The configure menu closes on route change.
- No CRUD actions, no appointment creation, no availability engine and no backend change exist in this feature.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add `react-router-dom` with `BrowserRouter` and replace the `index.jsx` pathname switch with a declarative route tree.
- **FR-002**: System MUST expose `/login`, `/register`, `/clinic`, `/clinic/:url_name/workers`, `/clinic/:url_name/rooms`, `/clinic/:url_name/patients`, and a `*` redirect to `/`.
- **FR-003**: `/` MUST redirect to `/clinic` when a session exists and to `/login` otherwise; `/login` MUST remain reachable with a stored refresh token.
- **FR-004**: A single `ProtectedLayout` MUST wrap `Shell`, own `restore_session`, `clear_tokens`, the `demo.notice` and the locale selector, and redirect unauthenticated users to `/login`. Session handling MUST NOT be duplicated per view.
- **FR-005**: `ClinicHome` MUST fetch `GET /clinic/locals` with `Authorization: Bearer <access token>` and `Accept-Language: <locale>`, and render one `LocalPanel` per returned local.
- **FR-006**: `LocalPanel` MUST be collapsible via a button with `aria-expanded` and `aria-controls`; the first local MUST be expanded by default and all others collapsed; panels MUST be independent.
- **FR-007**: Each expanded panel MUST contain an `AgendaPanel` showing today's date formatted with `Intl.DateTimeFormat(locale)` and a translated `clinic.agenda_empty` state.
- **FR-008**: Each expanded panel MUST contain a patients button with an inline person SVG (`aria-hidden`), the catalogued `action.patients` label and a count badge sourced from a single `AGENDA_COUNT = 0` constant, labelled by a catalogued `aria-label`.
- **FR-009**: Activating the patients button MUST navigate to `/clinic/:url_name/patients`.
- **FR-010**: Each panel header MUST contain a `ConfigureMenu`: a gear-icon button with the catalogued `action.configure` label, `aria-haspopup="menu"` and `aria-expanded`, opening a `role="menu"` with exactly two `role="menuitem"` options — `configure.workers` (workers icon) and `configure.rooms` (rooms icon).
- **FR-011**: `ConfigureMenu` MUST close on Escape, on outside click and on route change, and MUST return focus to its trigger on close.
- **FR-012**: The workers and rooms options MUST navigate to `/clinic/:url_name/workers` and `/clinic/:url_name/rooms` respectively.
- **FR-013**: System MUST provide four inline SVG icons (person, gear, workers, rooms) via a single `Icon` component with `aria-hidden="true"`; no icon font or library is permitted.
- **FR-014**: A single `ManagementView` MUST serve the workers, rooms and patients routes, reading `url_name` from `useParams` and `section` from the route, fetching `GET /clinic/locals/{url_name}/workers` or `/rooms` for those sections and showing a catalogued empty state when the list is empty.
- **FR-015**: The patients section MUST show the same locale-formatted today's date, the same `0` count and the same translated empty state as `AgendaPanel`.
- **FR-016**: All three management views MUST include a catalogued back link to `/clinic` and MUST render inside `ProtectedLayout`.
- **FR-017**: All new visible text MUST resolve from `t(locale, key)` with keys added to both `en` and `es` catalogs; adding a text locale MUST require only a new catalog.
- **FR-017a**: The locale selector MUST offer three region options — `English (US)` (`en-US`), `English (UK)` (`en-GB`) and `Español (España)` (`es-ES`) — with catalogued labels. Each option MUST pair a text catalog (`en` or `es`) with a full BCP-47 format tag; text locale and format locale MUST be separate concerns.
- **FR-017b**: `resolve_locale()` MUST default to the browser's full language tag, mapping `en-GB` (and `en-AU`/`en-NZ`/`en-IE`) to `en-GB`, other `en*` to `en-US`, `es*` to `es-ES`, and anything else to `en-US`. A previously stored bare `en`/`es` value MUST be normalised to `en-US`/`es-ES`.
- **FR-017c**: `t(locale, key)` MUST resolve through the region descriptor to the correct text catalog; `Intl.DateTimeFormat` MUST receive the region tag directly. `document.documentElement.lang` MUST carry the region tag.
- **FR-017d**: A single `LocaleProvider` MUST own the locale state so changing the selector updates `Shell`, `ClinicHome`, `LocalPanel`, `AgendaPanel`, `ConfigureMenu` and `ManagementView` in the same render. `use_locale()` MUST read from that context and MUST fail loudly when no provider exists.
- **FR-018**: `Login.jsx` MUST navigate to `/clinic` on success via `useNavigate`; `Register.jsx` MUST keep navigating to `/login` on success (supersedes feature 004 FR-018's `/` destination).
- **FR-019**: `App.jsx` exports (`Shell`, `use_locale`, `api_url`, `Field`, `Status`, `Link`, token helpers, `restore_session`) MUST be reused unchanged; no duplicate session or locale logic.
- **FR-020**: System MUST NOT add any dependency other than `react-router-dom`, MUST NOT change the backend, and MUST NOT add CRUD forms or appointment endpoints.
- **FR-021**: `README.md` MUST be updated so `/login` is documented as the sign-in path and `/clinic` as the post-login home; the `demo.notice` warning MUST remain documented.
- **FR-022**: `npm run build` MUST succeed and the existing `/login` and `/register` views MUST remain visually unchanged.
- **FR-023**: System MUST add a `node --test` file covering catalog key parity between `en` and `es` and locale-aware date formatting, with no new test dependency.

### Key Entities

- **ClinicHome**: the protected landing view listing the caller's locals.
- **LocalPanel**: a collapsible section for one `ClinicLocal`, holding the configure menu, patients button and agenda panel.
- **AgendaPanel**: today's date plus an empty agenda state and a zero appointment count.
- **ConfigureMenu**: an accessible two-option navigation menu.
- **ManagementView**: a catalogued read-only view for workers, rooms or patients of one local.
- **Icon**: four inline SVG glyphs keyed by name.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `ClinicLocal.name`, `url_name`, `telephone`, `address` | non-personal premises data | Identify and label a clinic premises on the home view; outside GDPR material scope. |
| `Worker.name`, `specialty` | staff contact data | List schedulable personnel for the configure view; Art. 6(1)(b) staff management. |
| `Room.code`, `name`, `active` | non-personal operational data | List premises for the configure view; outside GDPR material scope. |
| Today's appointment count | aggregate, non-identifying | Show workload at a glance; no patient identifier behind it. |

No patient record is read, displayed or referenced. No `clinical_record_number`, patient `id`, diagnosis, note or contact data appears anywhere in this feature.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b) for staff data and operational premises data. Art. 9 is not triggered because no clinical data is processed by the frontend in this feature.
- **Retention**: no new data is stored by the frontend. The access token stays in memory and the refresh token in `localStorage` as established in feature 004; collapse and menu state are ephemeral and discarded on reload.
- **Access & audit**: the frontend calls only `GET /clinic/locals` and the workers/rooms collection endpoints. Patient endpoints are NOT called, so no clinical audit events are emitted by this feature. When the future agenda endpoint is added, every read MUST emit the feature 005 audit events with the token's `sub` as actor.
- **Erasure / portability impact**: unchanged from features 005/006. Erasing a clinic cascades to its locals, so the home view then shows `status.no_locals`. No frontend cache of personal data survives erasure.
- **Cross-feature exposure**: no patient value appears in any URL, log, error, analytics payload or DOM. Route parameters carry only `url_name` (a business-name slug). Error responses are never echoed verbatim; only stable catalogued messages are rendered. The `demo.notice` warning stays visible on every protected view because the constitution requires it for a demo holding health-adjacent data.
- **Encryption**: encryption in transit via production HTTPS (existing README requirement). Encryption at rest for identifying patient data remains a documented `shortcut:` from spec 005, to be resolved before patient names are introduced.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: A successful login lands on `/clinic`; a direct unauthenticated hit redirects to `/login`; a reload with a refresh token restores the session.
- **SC-002**: With three locals, three independent collapsible panels render, first expanded, and each toggle updates `aria-expanded` correctly.
- **SC-003**: Every expanded panel shows a person-icon patients button with a catalogued label and a `0` badge, plus an agenda panel with the locale-formatted today's date and a translated empty state.
- **SC-004**: The gear dropdown opens exactly two labelled, icon-bearing options, closes on Escape/outside click/route change, returns focus, and navigates to the correct `:url_name` route.
- **SC-005**: The workers, rooms and patients views render catalogued content, fetch their existing endpoints where applicable, and link back to `/clinic`.
- **SC-006**: Every new visible string resolves in both `en` and `es`; catalog key parity passes; `en-US`, `en-GB` and `es-ES` produce distinct, correct date ordering; switching the selector updates every view in one render.
- **SC-007**: No patient value, `clinical_record_number` or patient UUID appears in any URL, DOM text, log or error.
- **SC-008**: `npm run build` succeeds, `/login` and `/register` remain unchanged, and `node --test` passes.
- **SC-009**: No dependency other than `react-router-dom` is added; no backend file is modified.

## Assumptions

- Appointments, availability and CRUD management are out of scope; `AGENDA_COUNT` and the empty agenda are placeholders documented with a `shortcut:` comment pointing at the future `GET /clinic/locals/{url_name}/agenda?date=...` endpoint.
- `react-router-dom` v7.18.7 with `BrowserRouter` is chosen deliberately because workers, appointments, resources and procedures management views arrive in the next specs; nested `:url_name` routes and a single protected layout are cheaper now than retrofitting a hand-rolled switch. Parcel's resolver does not honor `react-router/dom`'s `exports` subpath, so a single `alias` entry in `frontend/package.json` points it at the shipped `dom-export.mjs`; this keeps the patched v7 (v6.30.6 carries open advisories) without a resolver fork.
- `BrowserRouter` direct hits to `/clinic/:url_name/...` require the deployment to serve `index.html` for unknown paths. Parcel's dev server already does this. `shortcut:` no SPA fallback is shipped for static `dist/` hosting; document it in the README and configure a reverse proxy or host fallback when a production static deploy is introduced.
- `/login` becomes the canonical sign-in path; `/` is a session-aware redirect. Feature 004's FR-018 (`register` success navigates to `/`) is superseded by FR-018 here (`/login`).
- `ClinicHome` fetches locals on mount only; no polling or websockets. A renamed local's slug is picked up on the next mount.
- The workers/rooms management views are read-only lists; editing arrives with the management specs.
- The frontend remains a demo: `package.json` keeps its `care-registration-demo` name and `demo.notice` stays on every protected view.
- `node --test` is used for pure helpers because it is built into Node; adding Vitest/Jest would be a second new dependency for a demo frontend.
- Text locale (`en`/`es`, catalog keys) is deliberately separate from format locale (full BCP-47 region tag). Region options are selector entries pointing at existing catalogs, not new locales, so adding a text locale still requires only a new catalog.
- `Accept-Language: en-GB` is sent to the backend, whose `resolve_locale()` already strips to the primary tag and falls back to `en`; no backend change is needed for regional variants.
- Appointment times are not displayed yet. When the agenda endpoint lands, times MUST use `Intl.DateTimeFormat(locale, { timeStyle: "short" })` with the same region tag; no hardcoded 12-hour/AM-PM format is permitted.
- The three artifacts live in `specs/007-clinic-home/` alongside specs 001–006, per constitution V; drafts were kept out of the repository while the planning agent was active and copied in as the final implementation step.
