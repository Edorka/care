# Implementation Plan: Catalog Forms

**Branch**: `010-catalog-forms` | **Date**: 2026-12-10 | **Spec**: `specs/010-catalog-forms/spec.md`
**Summary**: A `CreateForm` parameterized by section and the minimal refactor of `ManagementView` to load, create, and refresh rooms, patients, and workers with the existing endpoints. Frontend only.

## Technical Context

**Language/Version**: JavaScript (React 19, JSX), Parcel 2  
**Primary Dependencies**: none new — `react`, `react-dom`, `react-router-dom` are already in `frontend/package.json` (constitution IV). Tests with `node --test`, built into Node.  
**Storage**: unchanged; data lives in PostgreSQL/SQLite via the existing endpoints.  
**Testing**: `node --test frontend/test/helpers.test.mjs` (catalog parity), `npm run build`, and browser verification against the spec 008 deployment.  
**Target Platform**: browser, same static bundle served by nginx (spec 008).  
**Constraints**: no new backend, no new routes, no dependencies, no strings outside catalogs, no clinical data in errors/logs.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy: inventory of the three data types, no new fields, no local cache, backend errors never rendered (including the `409` that may contain `clinical_record_number`), no `console.log`, no identifiers in URLs/logs/analytics. Audit and erasure remain in the backend unchanged. |
| II. Hexagonal: no inward dependency violations | PASS | `backend/` is not touched at all. Layers remain intact; the frontend consumes the same HTTP ports. |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | All new labels, buttons, error states, and confirmations go to `CATALOGS.en`/`CATALOGS.es` with stable keys. Specialties reuse `specialty.*`. `created_at` is formatted with `Intl.DateTimeFormat(locale)`, not with `slice` or concatenation. |
| IV. Brevity: every dependency justified | PASS | Zero dependencies. One new component, one descriptor, one extracted `load_items` function, catalog keys, and minimal CSS rules. No speculative abstractions, no editing/deletion/pagination. |
| V. SDD: spec approved before this plan | PASS | `specs/010-catalog-forms/spec.md` written beforehand; tasks below. |

## Project Structure

```text
frontend/src/
  CreateForm.jsx        registration component + per-section descriptor
  ManagementView.jsx    loading extracted to load_items, form + list, real patients
  messages.js           new keys in en/es
  styles.css            minimal rules for .create-form and .item-list time
frontend/test/
  helpers.test.mjs      unchanged (already validates parity and no-empty)
```

`App.jsx` receives two small additions: `authenticated_post(path, locale, body)`, sibling of `authenticated_get`, so that the `Authorization`/`Accept-Language`/`Content-Type` headers are not duplicated in `CreateForm`; and `data-discover="false"` on the `Link` helper's `<a>`, which stops React Router v7 from intercepting that link (see "Post-release fix" in `tasks.md`). No files under `backend/`, `migrations/`, `deploy/`, `AgendaPanel.jsx`, `LocalPanel.jsx`, `ClinicHome.jsx`, or `routes.jsx` are created or modified.

## Design

### Section descriptor
A single `CREATE_FORMS` object in `CreateForm.jsx`, with one entry per section:

| Section | Fields | Endpoint | Action key |
|---|---|---|---|
| `rooms` | `code` (text), `name` (text) | `rooms` | `action.create_room` |
| `patients` | `clinical_record_number` (text) | `patients` | `action.create_patient` |
| `workers` | `name` (text), `specialty` (select) | `workers` | `action.create_worker` |

Each field declares `id`, `label` (catalog key), `type`, and, for the select, `options` with the four values of `WorkerSpecialty`. The enum values are written literally in the descriptor: the frontend imports nothing from the backend and the `specialty.*` keys already exist in both catalogs.

### `CreateForm`
- Props: `section`, `url_name`, `locale`, `on_created`.
- State: `fields` (initialized from the descriptor) and `submitting`.
- `handle_submit`: `authenticated_post(path, locale, fields)` — reuses the helper added in `App.jsx`, without duplicating session or header logic.
- `path` is built as `/clinic/locals/${encodeURIComponent(url_name)}/${descriptor.endpoint}`, the same as in `ManagementView`.
- `401` → `clear_tokens()` + `navigate("/login", { replace: true, state: { expired: true } })`. Any other `!response.ok` → `on_error(t(locale, "status.create_failed"))` **without reading or rendering the body**. Network error → the same message.
- `201` → clear `fields`, `on_created()`, and `on_status({ kind: "success", content: t(locale, "status.created") })`.
- Button `disabled={submitting}` and `aria-busy` on the form during submission.
- The `select` is marked up with `<label htmlFor>` + `<span>` like `Field`, and `<option value={enum}>` with `t(locale, "specialty.<enum>")`.

### `ManagementView`
- Extract the current `fetch` into `load_items(section, url_name, locale)` that returns the list or throws, with today's same `401` handling. The `useEffect` and the refresh after creating call that function.
- `section === "patients"` stops doing an early `return`: it loads `GET .../patients` and renders the list with `clinical_record_number` and `created_at` formatted by `Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" })`.
- `AgendaPanel` is removed from this view (it stays alive in `LocalPanel` for the home); spec 011 will connect it to real appointments.
- The list `key` remains `item.id`; for `patients` the medical record number and the date are shown, never the UUID.
- `CreateForm` is rendered above the list for the three sections.

### Catalogs
New keys in `en` and `es`: `field.code`, `field.specialty`, `field.clinical_record_number`, `action.create_room`, `action.create_patient`, `action.create_worker`, `status.created`, `status.create_failed`. `field.name` and `specialty.*` are reused.

### Styles
Minimal rules: separation of the form from the list, `select` at full width like the `input`s, and a style for the date in `.item-meta`. It builds on the existing rules for `label`, `input`, `button`, `.status`, `.item-list`.

## Privacy Controls Design

The only Art. 9 data is `clinical_record_number`. Concrete controls:
- The value exists only in component state and in the `POST` `body`; it is cleared upon receiving `201`.
- No `catch`, `then`, or handler reads `response.json()` on error, so a `409` with the number in `detail` never reaches the DOM or the console.
- No `console.log`/`console.error` is added anywhere in the new code.
- The URL contains only `url_name` (business slug) and the section name; never a patient UUID nor the medical record number.
- The `Authorization` and `Accept-Language` headers contain no clinical data.
- No local storage of results: no new `localStorage`.

## i18n Points

All new visible strings are resolved with `t(locale, key)`. `created_at` arrives as ISO 8601 from the backend and is formatted with `Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" })`, receiving the full region tag (`en-US`/`en-GB`/`es-ES`) that `LOCALES` already produces. The specialty `select` translates the labels but sends the enum code. No localized text is added to the data model (constitution III).

## Complexity Tracking

No constitution violation is taken.

| Decision | Rejected alternative | Reason |
|---|---|---|
| A single `CreateForm` with descriptor | Three `RoomForm`/`PatientForm`/`WorkerForm` components | It would duplicate `fetch`, `401`, error, and cleanup handling three times. |
| Literal specialty values in the descriptor | Import the enum from the backend or do a metadata `GET` | The frontend cannot import Python and no metadata endpoint exists; the 4 keys are already cataloged. |
| No duplicate client-side validation | Replicate the backend's `max_length`/regex | The backend already validates and errors are shown cataloged; duplicating would be dead code. |

## Re-check after design

I–V remain PASS: the backend is not touched, no dependencies or routes are added, all new strings go to the catalog, and the only clinical data stays confined to the `POST` body without appearing in errors, logs, or URLs.
