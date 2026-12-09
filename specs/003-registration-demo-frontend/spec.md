# Feature Specification: Registration Demo Frontend

**Feature Branch**: `003-registration-demo-frontend`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: A Parcel-built React frontend demonstrating clinic registration, with a live brand-color theme picker, a persisted en/es language selector, and CORS enabled on the backend through an environment flag.

## User Stories

### User Story 1 – Register a clinic through the demo UI (Priority: P1)

A visitor fills in clinic data, owner data and the first local, previews the clinic's brand color applied to the form live, and submits to `POST /clinics/register`.

**Why this priority**: feature 002 exposes the endpoint but nothing exercises it from a browser.

**Independent Test**: with the backend running, a successful submission shows the returned ids; a duplicate email shows the backend's translated message.

**Acceptance Scenarios**:

1. **Given** the page loads, **When** nothing has been entered, **Then** fields appear in the order clinic data, owner data, first local, with a note that more locals can be added after registration.
2. **Given** the color input changes, **Then** the form's primary color updates immediately and the value is submitted as `clinic.brand_color`.
3. **Given** valid data, **When** submitted, **Then** the ids returned by the backend are displayed and no password value is shown.
4. **Given** a duplicate email, **Then** the backend's `detail` is displayed in the currently selected language.
5. **Given** a structural validation error, **Then** the frontend shows a catalogued generic message, not raw backend codes.

### User Story 2 – Choose and persist the interface language (Priority: P1)

A visitor selects Spanish or English from a top-right control; all visible text changes and the choice survives reloads.

**Why this priority**: constitution principle III requires no hardcoded user-facing strings and locale addition without code changes.

**Independent Test**: switch language, reload, confirm every label, placeholder, note and status message is translated.

**Acceptance Scenarios**:

1. **Given** a first visit with `navigator.language` = `es`, **Then** the form renders in Spanish.
2. **Given** a stored locale, **Then** it takes precedence over `navigator.language` and no untranslated flash occurs.
3. **Given** the language is changed, **Then** it is written to `localStorage` and sent as `Accept-Language` on subsequent API calls.
4. **Given** a new catalog is added, **Then** no component code changes are needed.
5. **Given** keyboard navigation, **Then** the language control is focusable and operable via a native select.

### User Story 3 – Serve the frontend from a deployed origin (Priority: P2)

The backend allows the frontend origin based on `CARE_ENV`.

**Why this priority**: a browser fetch from Parcel's dev server to the API is blocked without CORS.

**Independent Test**: a cross-origin `fetch` from the dev origin succeeds; a production start without `CARE_FRONTEND_ORIGIN` fails fast.

**Acceptance Scenarios**:

1. **Given** `CARE_ENV=development`, **Then** CORS allows `http://localhost:1234`.
2. **Given** `CARE_ENV=production` and `CARE_FRONTEND_ORIGIN` set, **Then** CORS allows exactly that origin.
3. **Given** `CARE_ENV=production` and `CARE_FRONTEND_ORIGIN` unset or a localhost value, **Then** startup fails with a clear configuration error.
4. **Given** any environment, **Then** wildcard origins are never used.

## Edge Cases

- Empty, malformed or structurally invalid submissions are handled without crashing.
- Network failure displays a catalogued message.
- `localStorage` unavailable (private mode) falls back to `navigator.language` without breaking rendering.
- Backend error payloads without `detail` fall back to the generic message.

## Requirements

### Functional Requirements

- **FR-001**: System MUST provide a Parcel-built React frontend under `frontend/`.
- **FR-002**: The form MUST present sections in the order clinic, owner, first local, and MUST state that more locals can be added after registration.
- **FR-003**: A native `<input type="color">` MUST drive both `clinic.brand_color` and a `--color-primary` CSS custom property set on `:root`, updating on every change.
- **FR-004**: All user-facing text MUST resolve from `en`/`es` message catalogs keyed by stable ids; adding a locale MUST require only a new catalog.
- **FR-005**: A top-right native select MUST switch locale, persist it in `localStorage`, initialize lazily from storage then `navigator.language` then `en`, and send `Accept-Language` on API calls.
- **FR-006**: A visible notice MUST state this is a simple demonstration and **must not be used with real patient data**.
- **FR-007**: Semantic API errors MUST display the backend `detail`; structural errors and network failures MUST use catalogued frontend messages.
- **FR-008**: The response MUST display `clinic_id`, `local_id` and `owner_id` and MUST NOT display the password.
- **FR-009**: Backend MUST add `CORSMiddleware`; `CARE_ENV=development` allows `http://localhost:1234`, `CARE_ENV=production` requires an explicit `https` non-local `CARE_FRONTEND_ORIGIN` and allows exactly that origin, failing fast otherwise. No wildcard origins. The expected production origin is `https://care.ai.abscin.de`.
- **FR-012**: The API URL MUST be configurable at build time via `CARE_API_URL`, defaulting to `http://localhost:8000/clinics/register`.
- **FR-010**: `node_modules/`, `dist/`, `.parcel-cache/` and `.env*` MUST be gitignored.
- **FR-011**: README MUST document how to run the demo and repeat the real-patient-data warning.

### Key Entities

- **Registration form state**: clinic name, brand color, owner name/surname/email/password, local name/telephone.
- **Locale preference**: `en` | `es`, stored in `localStorage` under `care.locale`.
- **Environment**: `CARE_ENV` (`development` | `production`), `CARE_FRONTEND_ORIGIN`.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| owner name, surname | ID (personal data, Art. 4(1)) | Entered into the existing feature 002 registration endpoint. |
| owner email | contact | Entered into the existing feature 002 registration endpoint. |
| owner password | credential | Entered into the existing feature 002 registration endpoint; never stored by the frontend. |
| clinic name, brand color, local name, local telephone | corporate data | Entered into the existing feature 002 registration endpoint. |
| `care.locale` in localStorage | preference | Interface language only; not personal data. |

### Processing Rules

- **Purpose & lawful basis**: demonstration of the existing registration flow; the backend persists the submitted account data under feature 002's lawful basis (Art. 6(1)(b)). Art. 9 is not triggered — **no patient data exists in this system yet**.
- **Retention**: the frontend retains nothing after submit except the locale preference; form state lives in memory only and the password is never logged, stored in localStorage, or placed in a URL.
- **Access & audit**: no clinical data exists, so no audit events. No analytics, tracking or third-party scripts are loaded.
- **Erasure / portability impact**: unchanged from feature 002; this UI adds no new data store.
- **Cross-feature exposure**: the demo notice is a **UI notice, not a technical control** — the endpoint still persists real account data and has no authentication. No patient data must ever be entered; the backend has no patient-data features. No name, surname, email or password reaches frontend logs, URLs, or error reporting.
- **Encryption in transit**: local development uses HTTP on localhost; a production deployment MUST serve both origins over HTTPS (documented in README).

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: A submission from the browser produces exactly one clinic, one local and one owner, visible through the existing API.
- **SC-002**: Switching locale translates every visible string and survives a reload.
- **SC-003**: Changing the color input updates the theme within the same interaction and the submitted `brand_color` equals the chosen hex.
- **SC-004**: No password value appears in the DOM after submit, in any URL, or in browser storage.
- **SC-005**: `CARE_ENV=production` without a valid `CARE_FRONTEND_ORIGIN` fails at startup.
- **SC-006**: Zero hardcoded user-facing strings outside the catalogs.

## Assumptions

- Parcel's default dev port is `1234`; the backend runs on `8000`.
- Parcel has no dev proxy, so CORS is required in development as well as production; the env flag selects the allowed origin rather than toggling CORS.
- API errors are displayed via the backend's already-catalogued `detail`; the frontend catalog covers only its own chrome, labels, notes and status messages.
- No frontend test runner is added for this demonstration; verification is manual in a browser. Backend tests remain green.
- No routing, state-management library, CSS framework, component library or i18n library is added.
- Deployment, HTTPS termination, authentication and patient-data features are out of scope.
