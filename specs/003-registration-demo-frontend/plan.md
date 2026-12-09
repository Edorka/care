# Implementation Plan: Registration Demo Frontend

**Branch**: `003-registration-demo-frontend` | **Date**: 2026-12-09 | **Spec**: specs/003-registration-demo-frontend/spec.md
**Summary**: Parcel + React demo form for `POST /clinics/register` with a live brand-color theme, persisted en/es locale, and env-driven CORS on the backend.

## Technical Context

**Language/Version**: Python 3.12+ (backend), TypeScript/JSX on Node 26 / npm 11 (frontend)  
**Primary Dependencies**: existing FastAPI/SQLAlchemy/Alembic/pytest; **new: `react`, `react-dom`, `parcel`** only.  
**Dependency justification (constitution IV)**: React requires a JSX transform and a dev server. Parcel provides both with a single dependency and zero configuration — `npx parcel frontend/index.html`. Rejected `react-scripts` (deprecated, ~1500 transitive packages, hidden config, peer conflicts on current Node), Vite (a visible config file and ~10 packages for no gain here), and full frameworks (routing/SSR are out of scope). No i18n library, no CSS framework, no state library: `localStorage`, CSS custom properties and `useState` are platform features.  
**Storage**: no new data store; `localStorage` holds only `care.locale`.  
**Testing**: backend pytest suite unchanged and green; frontend verification manual in a browser (no test runner added).  
**Target Platform**: browser + local dev servers; production origin configurable.

## Constitution Check (GATE — before design)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | spec Privacy section inventories the personal data entered through the UI; no new store; password never logged/stored/in URL; demo notice explicitly forbids real patient data; HTTPS noted for prod |
| II. Hexagonal | PASS | CORS + env origin resolution live only in `infrastructure/http`; domain/application untouched; no framework types leak inward |
| III. i18n | PASS | `en`/`es` catalogs keyed by stable ids; all visible strings resolve through `t()`; new locale = new catalog entry only; `Accept-Language` sent to reuse backend catalogs |
| IV. Brevity | PASS | three new dependencies, justified above; no config file; one `App` component; native `<select>` and `<input type="color">`; no comments |
| V. SDD | PASS | spec approved before this plan |

## Project Structure

```text
frontend/
  package.json          scripts: start (parcel), build (parcel build)
  index.html            root div + module script
  src/
    index.jsx           ReactDOM root
    messages.js         en/es catalogs, t(), resolve_locale(), read/write stored locale
    App.jsx             form, sections, color theme, fetch, status
    styles.css          layout, --color-primary driven rules
backend/care/infrastructure/http/
  app.py                +CORSMiddleware wired from allowed_origin()
  origins.py            allowed_origin_from_env() + fail-fast guard
.gitignore              +node_modules/, dist/, .parcel-cache/, .env*
README.md               +"Frontend (demo)" section
```

## Design Decisions

**CORS / env flag.** New `infrastructure/http/origins.py` mirrors the existing `database_url_from_env()` pattern:

- `CARE_ENV` defaults to `development`; allowed origin `http://localhost:1234`.
- `CARE_ENV=production` reads `CARE_FRONTEND_ORIGIN`; raises `RuntimeError` if missing, if it is a localhost value, or if it is `*`.
- Any other `CARE_ENV` value raises `RuntimeError`.
- `build_app(session_factory, allowed_origin)` adds `CORSMiddleware(allow_origins=[allowed_origin], allow_methods=["*"], allow_headers=["*"])`. `allow_methods`/`allow_headers` are not origins — restricting them would break `Accept-Language` and `Content-Type`. No `allow_credentials`. The composition root at the bottom of `app.py` passes `allowed_origin_from_env()`; `tests/conftest.py` passes `DEVELOPMENT_ORIGIN` explicitly, keeping `build_app` pure and tests independent of shell env.

- `CARE_API_URL` is inlined by Parcel at build time (default `http://localhost:8000/clinics/register`) so a production build can target a different API host.

**Locale.** `messages.js` exports `CATALOGS = { en: {...}, es: {...} }`. `resolve_locale()` order: stored `localStorage` value if it is a catalog key → `navigator.language` primary tag if it is a catalog key → `en`. `useState(resolve_locale)` initializes lazily so no flash. `setLocale` writes `localStorage` then sets state. `t(locale, key)` returns `CATALOGS[locale][key]`. Adding a locale = one new `CATALOGS` entry; the `<select>` options are derived from `Object.keys(CATALOGS)`.

**Theme.** `useState("#0f8b8d")` for `brandColor`. A `useEffect` sets `document.documentElement.style.setProperty("--color-primary", brandColor)`. The `<input type="color">` `onChange` updates state on every interaction; the same value is submitted as `clinic.brand_color`. Backend normalizes to lowercase, which the native input already produces.

**Form.** One `useState` object for all fields; a single `handleChange` keyed by `name`. Sections rendered in order clinic → owner → local, each with a catalogued heading. Note under the local section. `onSubmit` calls `fetch` with `Accept-Language`, `Content-Type: application/json`, and the nested payload matching `ClinicRegister`.

**Errors / status.** Success shows the three ids. Semantic errors (`detail` present) show `detail`. Structural 422 (`detail` is an array) and network failures show `t(locale, "status.generic_error")`. Submitting state disables the button and shows a catalogued message. Password is never rendered after submit and is not part of any URL or storage.

**Demo notice.** A `<p>` at the top with `t(locale, "demo.notice")`, containing both required statements in each catalog.

**Accessibility.** Native `<label>` for every field, native `<select>` with a label, native color input; no ARIA needed.

**Gitignore / README.** Four ignore lines; README gets run commands for backend (`uvicorn`), frontend (`npm start`), the env vars, and the real-patient-data warning.

## Privacy Controls Design

No new collection beyond what feature 002 already receives. Frontend adds no logging, no analytics, no third-party scripts, no persistence of form data. `localStorage` holds only a two-value preference. The demo notice is worded as an explicit prohibition rather than implying data is discarded.

## Complexity Tracking

| Addition | Justification | Rejected alternative |
|---|---|---|
| `parcel` | JSX transform + dev server, one dependency, zero config | `react-scripts` (deprecated/heavy), Vite (config file) |
| `origins.py` | CORS origin is a trust boundary needing fail-fast guard | Inline `os.environ` reads in `app.py` (harder to test, no guard) |
| `useEffect` for CSS var | Only way to update `:root` from React state | CSS-in-JS library |

## Constitution Check (re-check after design)

All five PASS. No inward dependency introduced. All user-facing strings are catalogued in both locales. Dependency count is three and justified. Spec approved before design; tasks derived from it.
