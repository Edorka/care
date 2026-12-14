# Feature Specification: Patients View and Day Navigation

**Feature Branch**: `018-patients-view`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: Simplify the patients view to patients with an appointment today plus a debounced search and the add-patient form at the bottom; rename its title to "Patients"; and move day-by-day agenda browsing with per-room grouping into the appointments view, where the dashboard button becomes "View all".

> **Artifact location note**: this draft is written to `/home/edorka/.opencode/plan` because the planning agent is restricted to that path. The first implementation task MUST move it to `specs/018-patients-view/spec.md` so the project's spec-driven convention (constitution V) is preserved.

## User Stories

### User Story 1 – The patients view shows who needs attention today (Priority: P1)

A worker opens `Patients` and sees only the patients who have an appointment today, so the list is an actionable "who is coming" list rather than a dump of all records with useless creation timestamps.

**Why this priority**: the current list shows `clinical_record_number` and `created_at`, neither of which helps a worker prepare the day.

**Independent Test**: with ten patients of whom three have an appointment today, the view lists exactly those three; their `created_at` is not displayed; the add-patient form sits below the list.

**Acceptance Scenarios**:

1. **Given** ten patients and appointments for three of them today, **When** the patients view loads, **Then** exactly those three `clinical_record_number`s appear, in a stable order, with no `created_at` value shown.
2. **Given** no appointments today, **When** the view loads, **Then** the translated empty state is shown without inventing rows.
3. **Given** the view title, **Then** it reads "Patients" / "Pacientes", not "Today's agenda" / "Agenda de hoy".
4. **Given** the add-patient form, **Then** it is rendered after the list and the empty state, never above them.
5. **Given** a patient created through the form, **When** creation succeeds, **Then** the list refreshes; the new patient appears only if they have an appointment today.
6. **Given** any failure loading appointments or patients, **When** it happens, **Then** a translated status message is shown and no raw error body is rendered.

### User Story 2 – Debounced search finds any patient (Priority: P1)

A worker types a fragment of a clinical record number into a search box at the top of the list; after a short pause the view shows all matching patients from the whole clinic, not just today's list, so a record can be found even without an appointment.

**Why this priority**: the default view is deliberately narrow; without a way to widen it the worker cannot look up other patients.

**Independent Test**: typing `DEMO-01` pauses for 300 ms and shows only the patients whose `clinical_record_number` contains `DEMO-01`, regardless of whether they have an appointment today; clearing the box restores today's list.

**Acceptance Scenarios**:

1. **Given** an empty search box, **When** the view loads, **Then** only patients with an appointment today are listed.
2. **Given** a non-empty search box, **When** 300 ms pass without further typing, **Then** the list is replaced by all patients whose `clinical_record_number` contains the query, case-insensitively, and today's-appointment filter is not applied.
3. **Given** rapid typing, **When** each keystroke arrives before the delay elapses, **Then** only the final value triggers the filtering; no intermediate request or re-render is performed.
4. **Given** a query with no match, **When** the debounce elapses, **Then** the translated "no matching patients" state is shown.
5. **Given** the search input, **Then** it is `type="search"`, has a catalogued placeholder and `aria-label`, and sits above the list.
6. **Given** the search box is cleared, **When** the debounce elapses, **Then** today's-appointment list is restored.

### User Story 3 – Day navigation and per-room grouping live in Appointments (Priority: P2)

A worker opens `Appointments` from the dashboard via "View all" and can move to the previous or next day and see the day's appointments grouped under each room, instead of one flat table.

**Why this priority**: today's agenda summary stays on the dashboard; detailed browsing belongs in the dedicated view.

**Independent Test**: with appointments on Monday and Tuesday, loading Monday shows four rows under Sala 1 and four under Sala 2; pressing "Next day" shows Tuesday's rows; pressing "Previous day" returns to Monday; the displayed date uses the locale's `Intl.DateTimeFormat`.

**Acceptance Scenarios**:

1. **Given** the appointments view, **When** it loads, **Then** it requests `GET .../appointments?date=` for the current UTC day and shows the locale-formatted date above the controls.
2. **Given** an "Appointments" button on the dashboard panel, **Then** its label is "View all" / "Ver todo" and it still navigates to the appointments view.
3. **Given** the appointments view, **When** "Previous day" or "Next day" is activated, **Then** the `?date=` query is recomputed for that day, the appointments are reloaded and no patient value enters the URL.
4. **Given** appointments for two rooms, **When** they are rendered, **Then** one section per room with appointments is shown, using the room's `name` from the already-loaded sources, with the rows ordered by `starts_at`.
5. **Given** a room with no appointments that day, **When** the view renders, **Then** that room is not shown.
6. **Given** no appointments that day, **When** the view renders, **Then** the translated empty state is shown.
7. **Given** create, edit, delete and register-consumption actions, **When** grouping is introduced, **Then** all of them still work and a mutation refreshes the currently displayed day.
8. **Given** every new visible string, **Then** it resolves from the `en` and `es` catalogs with identical keys.

## Edge Cases

- The "today" filter uses the UTC day of `starts_at`, matching the existing `?date=` backend filter; `shortcut:` no per-clinic timezone conversion exists, inherited from spec 011.
- A patient with two appointments today appears once in the patients list; deduplication is by `patient_id`.
- Search matches only `clinical_record_number`, the only patient field the schema exposes; no name, birth date or contact data exists to search.
- Search is debounced with `setTimeout` and `useEffect` only; no new dependency is added.
- Room names come from the rooms already loaded into `sources` by the appointments view; no extra endpoint call is introduced for grouping.
- The default patients list is derived from `GET .../appointments?date=` plus `GET .../patients`; it never reads clinical details beyond `patient_id` and `starts_at`.
- The dashboard keeps only its existing navigation buttons and the per-local panels; no agenda summary is duplicated there beyond what spec 007 already defines.
- No patient identifier appears in a URL, log, error or analytics payload; routes carry only `url_name` and opaque appointment ids.
- `shortcut:` patients without an appointment today are reachable only through search; a separate "all patients" toggle is deliberately not added.
- `shortcut:` "today" means the UTC calendar day of `starts_at`, consistent with spec 011's `?date=` filter. A user in UTC+1 sees the previous day's list between 00:00 and 01:00 local (02:00 in summer); a per-clinic timezone is out of scope and would require widening the agenda request to a UTC range.
- Appointments whose room no longer exists (`delete_room` leaves `appointments.room_id` without an FK) are kept in an "Other" section so a day with appointments never renders an empty state.

## Requirements

### Functional Requirements

- **FR-001**: The patients section of `ManagementView` MUST list only patients who have an appointment on the current UTC day, deduplicated by `patient_id`, showing `clinical_record_number` and no `created_at`.
- **FR-002**: The patients section MUST have a `type="search"` input above the list with a catalogued placeholder and `aria-label`, debounced by 300 ms using stdlib timers only.
- **FR-003**: When the search query is non-empty, the view MUST filter all patients of the local by case-insensitive substring of `clinical_record_number` and MUST NOT apply today's-appointment filter; when the query is empty, today's-appointment list MUST be restored.
- **FR-004**: The add-patient `CreateForm` MUST be rendered after the list and empty state in the patients section; its behaviour and endpoint MUST remain unchanged.
- **FR-005**: The patients section title MUST resolve to "Patients" / "Pacientes" by changing the value of `placeholder.patients` in both catalogs, without adding a new key.
- **FR-006**: `AppointmentsView` MUST expose "Previous day" and "Next day" controls, compute the UTC date string for the displayed day and reload `GET .../appointments?date=` on change, keeping the current day in component state only.
- **FR-007**: `AppointmentsView` MUST group the displayed appointments by `room_id` and render one section per room that has rows, ordered by `starts_at` within each section, using the room name from `sources.rooms`.
- **FR-008**: The dashboard button in `LocalPanel` that currently reads "Appointments" MUST be relabelled through a new catalogued key `action.view_all` with values "View all" / "Ver todo", and MUST keep navigating to the appointments view.
- **FR-009**: All mutation flows (create, edit, delete, register consumption) MUST keep working after grouping and MUST reload the currently displayed day.
- **FR-010**: All new visible text MUST resolve from the `en` and `es` catalogs; parity MUST hold and be checked by `frontend/test/helpers.test.mjs`.
- **FR-011**: System MUST NOT add dependencies, backend endpoints, migrations or new routes; `patient_id` MUST NOT appear in any URL other than opaque appointment ids already in use.
- **FR-012**: System MUST add frontend tests using built-in `node --test` for the search predicate and day arithmetic, and `npm run build` MUST pass.

### Key Entities

- **Today's patient list**: derived view of patients with an appointment on the current UTC day; no new entity or endpoint.
- **Search predicate**: case-insensitive substring match on `clinical_record_number` over all patients of the local.
- **Day cursor**: component-local UTC date used by the appointments view to build the `?date=` query.
- **Room group**: appointments sharing a `room_id`, rendered under that room's name.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `Patient.clinical_record_number` | pseudonymous health-record identifier | Identify who is coming today and match search; Art. 6(1)(b)/(f), Art. 9 already engaged by the existing appointment view. |
| `Appointment.patient_id`, `starts_at` | pseudonymous health data | Derive today's patient list and group appointments; already audited by spec 011. |
| `Room.name` | non-personal premises data | Label each appointment group; outside GDPR material scope. |

No new personal data is collected or stored. The created_at timestamp is removed from display, reducing exposure.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b)/(f) for scheduling and Art. 9 for the existing clinical appointment context; this change only reorganises already-authorized views.
- **Retention**: no new storage; all state is component-local and discarded on reload.
- **Access & audit**: the view calls only existing authenticated endpoints (`patients`, `appointments`, `rooms`); every clinical read continues to emit the audit events defined in spec 011. No new request bypasses authentication.
- **Erasure / portability impact**: unchanged; no cached patient data survives erasure.
- **Cross-feature exposure**: no patient value reaches a URL, log, error or analytics payload; the `?date=` query contains only a UTC date. Search input is never logged or echoed in an error.
- **Encryption**: unchanged; HTTPS in transit via the existing deployment.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: With three of ten patients booked today, the patients view lists exactly those three, without `created_at`, and the add form is below the list.
- **SC-002**: A search typed and paused for 300 ms filters all patients by record number and ignores today's filter; clearing restores it.
- **SC-003**: The patients view title reads "Patients" / "Pacientes" in both locales.
- **SC-004**: The dashboard appointment button reads "View all" / "Ver todo" and still navigates correctly.
- **SC-005**: Prev/next day reloads the correct `?date=` list and shows one section per room with appointments, ordered by time.
- **SC-006**: Create, edit, delete and consumption flows still work from the grouped view.
- **SC-007**: `node --test` and `npm run build` pass; catalog parity holds; no new dependency or backend change.
- **SC-008**: No patient value appears in any URL, log, error or analytics payload.

## Assumptions

- "Today" means the UTC calendar day of `starts_at`, consistent with spec 011's `?date=` filter and its documented timezone shortcut.
- The patients view is reached from the dashboard's Patients button; `ManagementView` already serves workers, rooms and patients from one component, so the change is scoped to the `patients` branch.
- Room names are available from `sources.rooms`, already loaded by `AppointmentsView`; no extra fetch is added.
- The search debounce is 300 ms, matching the user's approval.
- Both GitHub artifacts are created in English: an issue describing the work and a PR from branch `018-patients-view`; only the i18n catalog values are translated.
- Specs are drafted in `/home/edorka/.opencode/plan/` during Plan mode and copied to `specs/018-patients-view/` at implementation time.
