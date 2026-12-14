# Implementation Plan: Patients View and Day Navigation

**Branch**: `018-patients-view` | **Date**: 2026-12-14 | **Spec**: specs/018-patients-view/spec.md (draft at /home/edorka/.opencode/plan/018-patients-view-spec.md)  
**Summary**: Turn the patients section into "who is coming today" plus a debounced all-patient search with the add form at the bottom; rename the title to "Patients"; move day browsing and per-room grouping into the appointments view; relabel the dashboard button to "View all". Frontend-only.

## Technical Context

**Language/Version**: JavaScript (React 19, JSX), Node built-in `node --test`.  
**Primary Dependencies**: none new. Reuse `react-router-dom`, `Intl.DateTimeFormat`, `authenticated_get`, `CreateForm`, `Modal`, `AppointmentForm`, `Icon`, `t()`.  
**Storage**: none; search query, debounce timer and day cursor are component-local state.  
**Testing**: `node --test` for pure helpers (search predicate, UTC day arithmetic); catalog parity test in `frontend/test/helpers.test.mjs`; `npm run build`.  
**Target Platform**: browser, demo frontend at `care.ai.abscin.de`.  
**Constraints**: no patient value in URLs/logs/errors; all visible text via en/es catalogs; no backend, dependency or route changes; preserve create/edit/delete/consumption flows.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec inventories `clinical_record_number`, `patient_id`, `starts_at` already used by spec 011; `created_at` removed from display; no new endpoint bypasses audit; search input never logged; `?date=` carries only a UTC date; no new storage |
| II. Hexagonal: no inward dependency violations | PASS | Frontend-only; backend layers untouched; existing authenticated helpers reused |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | `placeholder.patients` value changed in both catalogs; new `action.view_all`, prev/next-day labels and no-match state added to en/es; dates formatted with `Intl.DateTimeFormat(locale, ...)`; parity test extended |
| IV. Brevity: every dependency justified | PASS | Zero new dependencies; debounce via `setTimeout`/`useEffect`; grouping reuses `sources.rooms`; one `ManagementView` still serves three sections |
| V. SDD: spec approved before this plan | PASS | spec.md drafted first; tasks derived from it; artifacts move into `specs/018-patients-view/` as T001 |

## Project Structure

```text
frontend/src/
  ManagementView.jsx   (+search state, debounce, today's patient derivation, reorder form)
  AppointmentsView.jsx (+day cursor, prev/next controls, group by room)
  LocalPanel.jsx       (relabel appointments button via action.view_all)
  messages.js          (change placeholder.patients; add action.view_all, no-match, prev/next-day keys in en/es)
  tests or helpers     (pure helpers for search predicate and day arithmetic)
frontend/test/
  helpers.test.mjs     (extend parity check; test search predicate and day arithmetic)
specs/018-patients-view/
  spec.md, plan.md, tasks.md   (moved here as T001)
```

No changes to: backend, migrations, `routes.jsx`, `CreateForm.jsx`, `AppointmentForm.jsx`, `Modal.jsx`, `styles.css` (unless a small layout rule is unavoidable).

## Design Decisions

**Today's patients without a backend call.** `ManagementView` already loads all patients from `GET .../patients`. Add one call to `GET .../appointments?date=<today>`, collect unique `patient_id`s from the response and filter the patients array. No new endpoint; the appointments read emits the spec 011 audit events. The `date` query is built from a local helper `utc_day(date)` returning `YYYY-MM-DD`, so it can be unit-tested with `node --test`.

**Debounce without a library.** Keep `query` (immediate input value) and `debounced_query` (after 300 ms) in state. A `useEffect` on `query` sets a `setTimeout(() => setDebouncedQuery(query), 300)` and clears it on change/unmount. Filtering derives from `debounced_query`, so typing before the deadline produces no intermediate re-render of the list.

**Filter switch.** `const visible = debounced_query ? patients.filter(p => p.clinical_record_number.toLowerCase().includes(debounced_query.trim().toLowerCase())) : todays_patients`. This is a pure function exported for testing. When the query is cleared, the view falls back to today's list automatically. A "no matching patients" catalogued empty state covers the zero-result case.

**Form at the bottom.** Move the `<CreateForm>` block in `ManagementView` to after the list/empty-state JSX. Because `CreateForm` is keyed by `section`, its internal state survives re-renders; the order change is pure JSX movement.

**Title.** Change the value of `placeholder.patients` in both catalogs to "Patients" / "Pacientes" rather than adding a new key — no other component reads that key for a different meaning.

**Day cursor in Appointments.** Keep `const [day, setDay] = useState(() => utc_day(new Date()))`; prev/next use `shift_day(day, ±1)` (pure helper using `Date.UTC` and `toISOString().slice(0, 10)`). `load_appointments` depends on `day` and rebuilds `${base}/appointments?date=${day}`. The displayed date uses `Intl.DateTimeFormat(locale, { dateStyle: "full", timeZone: "UTC" }).format(new Date(`${day}T00:00:00Z`))`.

**Grouping by room.** After loading, `const groups = rooms.map(room => ({ room, items: appointments.filter(a => a.room_id === room.id).sort(by starts_at) })).filter(g => g.items.length)`. Render one `<table className="appointments-table">` per group under an `<h3>{room.name}</h3>`, preserving all existing row actions and the consumption modal. Appointments whose `room_id` is not in `sources.rooms` are ignored — the backend only ever returns valid room ids.

**Dashboard button.** `LocalPanel` keeps its three buttons; the appointments button's label becomes `t(locale, "action.view_all")` ("View all" / "Ver todo"). Navigation target unchanged.

**i18n keys** (both catalogs): change `placeholder.patients`; add `action.view_all`, `action.prev_day`, `action.next_day`, `placeholder.no_matching_patients`. All other keys reused. Parity test in `helpers.test.mjs` already compares key sets.

**Tests.** Export `search_patients(patients, query)` and `shift_day(day, delta)` from a small pure module or from the components; `node --test` asserts substring, case-insensitivity, empty-query fallback, day rollover across month/year, and catalog parity. `npm run build` must pass.

## Privacy Controls Design

The patients view reads only `clinical_record_number` for display and `patient_id` from appointments to decide who is listed; it no longer displays `created_at`. All reads go through the same authenticated endpoints that already emit audit events. The search query stays in component state and is never sent to the backend, logged or echoed in an error. The `?date=` value is a date string, not a patient value. No new cache or storage is introduced, so erasure of a patient is reflected on the next load.

## i18n Points

`messages.js`: change the two `placeholder.patients` values; add four keys per catalog. All new JSX text uses `t(locale, key)`; the displayed day uses `Intl.DateTimeFormat(locale, { dateStyle: "full", timeZone: "UTC" })`. No string concatenation for dates or numbers. `frontend/test/helpers.test.mjs` extends the parity assertion to the new keys.

## Complexity Tracking

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two states for the search (`query` + `debounced_query`) | 300 ms debounce without a dependency | A single state would filter on every keystroke, violating FR-003 |
| Additional `GET .../appointments?date=` in the patients view | "Who is coming today" cannot be derived from the patients list alone | Adding a backend flag to `GET .../patients` would change the HTTP contract (FR-011 forbids it) |

## Constitution Check (re-check after design)

All five principles still PASS. No dependency, no backend change, no route change. All new UI strings are catalogued in en/es with parity enforced; dates use `Intl`. No new patient exposure — the view actually removes a displayed timestamp. Spec approved before design; tasks derived from it; artifacts move into `specs/018-patients-view/` as T001.

## Implementation Tasks (outline; full checklist in tasks.md)

1. Move the three spec artifacts into `specs/018-patients-view/`.
2. Add the pure helpers and `node --test` coverage for search + day arithmetic.
3. Update `ManagementView.jsx`: today's patients, debounced search, form at the bottom, title key value.
4. Update `AppointmentsView.jsx`: day cursor, prev/next controls, per-room grouping.
5. Relabel the dashboard button in `LocalPanel.jsx` and update both catalogs.
6. Run `node --test`, `npm run build`; verify in the browser with the demo credentials.
7. Create the GitHub issue and the PR from branch `018-patients-view`.
