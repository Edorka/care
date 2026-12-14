# Feature Specification: Patients UI and Agenda Layout Fixes

**Feature Branch**: `020-patients-ui-fixes`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: Fix three UI regressions from spec 018: blank patient rows (wrong field mapping), a clear (X) button inside the debounced search input, and compact flex layouts for day navigation and the appointment form's resource picker.

> **Artifact location note**: this draft is written to `/home/edorka/.opencode/plan` because the planning agent is restricted to that path. The first implementation task MUST move it to `specs/020-patients-ui-fixes/spec.md` so the project's spec-driven convention (constitution V) is preserved.

## User Stories

### User Story 1 – Patient rows show the clinical record number (Priority: P1)

A worker opens Patients and can actually read who is listed: each row shows the clinical record number, which is the only patient identifier the schema exposes.

**Why this priority**: the rows currently render with their border but no text, because spec 018's simplified `item_label` maps patients through `code`/`name`, fields a `Patient` does not have. The list is unusable.

**Independent Test**: with three patients booked today, each row displays its `clinical_record_number` (e.g. `DEMO-001`) as visible text, and no `undefined` appears in the DOM.

**Acceptance Scenarios**:

1. **Given** patients with appointments today, **When** the patients view renders, **Then** each row shows the patient's `clinical_record_number` in the main text slot.
2. **Given** the patient list, **Then** no row is empty and the string `undefined` never appears.
3. **Given** a worker, **When** they read the list, **Then** it is clear which patients need attention without opening another view.
4. **Given** the workers and rooms sections of the same component, **When** they render, **Then** they keep their existing `name`/`specialty` and `code`/`name` labels respectively — the fix is scoped to patients.

### User Story 2 – Clear the search with an X inside the input (Priority: P2)

A worker can clear the patient search instantly with a visible X button inside the input, instead of waiting for the 300 ms debounce after deleting text character by character.

**Why this priority**: the debounce makes typing smooth but clearing slow and tedious; the worker wants today's list back immediately.

**Independent Test**: typing `DEMO-01` filters the list, pressing the X empties the input and restores today's list in the same render, without waiting 300 ms.

**Acceptance Scenarios**:

1. **Given** an empty search input, **When** the view renders, **Then** no X button is visible.
2. **Given** non-empty text, **When** the view renders, **Then** an X button is visible inside the input on the trailing edge.
3. **Given** the X button, **When** activated, **Then** `query` and `debounced_query` both become empty immediately and today's-appointment list is restored without a 300 ms delay.
4. **Given** the X button, **Then** it has a catalogued `aria-label` in en/es and does not submit any form.
5. **Given** focus, **When** the X is activated, **Then** focus remains in or returns to the search input so typing can continue.
6. **Given** the native `type="search"` clear affordance in some browsers, **Then** the custom X is still present and consistent across browsers.

### User Story 3 – Compact day navigation and resource picker (Priority: P2)

The appointments day controls and the "Recursos a utilizar" picker use compact flex rows: arrows for previous/next day with descriptive alt/aria labels, and number inputs 4ch wide with the remaining space for the equipment description.

**Why this priority**: text buttons waste horizontal space and the resource number inputs are wider than needed, making both controls look clumsy.

**Independent Test**: with two rooms and four resources, the day controls show two arrow buttons around the date, and each resource row has a 4ch number input followed by the equipment text filling the rest of the row.

**Acceptance Scenarios**:

1. **Given** the appointments view, **When** it renders, **Then** `.day-navigation` uses `display: flex` with `flex-direction: row`, the date in the middle and one arrow button on each side.
2. **Given** the previous/next buttons, **Then** each shows an arrow glyph and has a catalogued `aria-label` / `title` stating it moves to the previous or next day; the glyph is `aria-hidden`.
3. **Given** the appointment form's resource picker, **When** resources exist, **Then** each option uses `display: flex; flex-direction: row`, the number input is `width: 4ch` (flex: none) and the description takes the remaining space.
4. **Given** both layouts, **When** the locale changes, **Then** all labels still resolve from en/es catalogs and no new dependency is added.

## Edge Cases

- `Patient` has only `clinical_record_number`, `local_id`, `id` and `created_at`; the `created_at` value stays hidden as decided in spec 018.
- The X button is rendered only when the input has text; the input keeps `type="search"` for keyboard accessibility.
- Clearing via X must cancel any pending debounce timer so a stale `setDebouncedQuery` cannot reapply the old query after clearing.
- Arrow buttons keep the existing `shift_day` UTC arithmetic; no change to the `?date=` filter or day cursor logic.
- The resource picker change is scoped to `AppointmentForm`; the "Register consumption" modal in `AppointmentsView` is explicitly out of scope (user decision).
- `4ch` is an CSS character-width unit; it is supported by modern browsers and needs no polyfill.
- No patient value reaches a URL, log, error or analytics payload; the X button only mutates component state.

## Requirements

### Functional Requirements

- **FR-001**: `item_label` in `ManagementView.jsx` MUST map the `patients` section to `{ main: item.clinical_record_number, meta: "" }` (or an equivalent that shows only the record number), while workers and rooms keep their current labels.
- **FR-002**: The patients list MUST NOT render `undefined` and MUST NOT display `created_at`; every row MUST show the `clinical_record_number` as visible text.
- **FR-003**: The patient search input MUST include a custom clear button visible only when `query` is non-empty, with a catalogued `aria-label`, `type="button"` and no form submission.
- **FR-004**: Activating the clear button MUST set both `query` and `debounced_query` to `""` synchronously, cancel the pending debounce timer and restore today's patient list in the same render.
- **FR-005**: Focus MUST remain on the search input after clearing; keyboard users can activate the button with Enter/Space.
- **FR-006**: `.day-navigation` MUST use `display: flex; flex-direction: row`, with previous arrow / date / next arrow in that order.
- **FR-007**: The day buttons MUST show arrow glyphs (`aria-hidden="true"`) and keep catalogued `aria-label` and `title` values that explicitly say "previous day" / "next day" in en/es.
- **FR-008**: `.resource-option` MUST use `display: flex; flex-direction: row`; its number input MUST be `width: 4ch; flex: none` and the description MUST fill the remaining row space.
- **FR-009**: All new visible text and accessible labels MUST resolve from the `en` and `es` catalogs; catalog parity MUST hold.
- **FR-010**: System MUST add `node --test` coverage that would have caught FR-001 (the patient label mapping), plus tests for the new catalog keys; `npm run build` MUST pass.
- **FR-011**: System MUST NOT add dependencies, backend changes, migrations or new routes.

### Key Entities

- **Patient row label**: mapping from `Patient` to visible text; the regression point of this spec.
- **Clear affordance**: in-input button that resets both search states synchronously.
- **Day navigation row**: arrow / date / arrow flex layout.
- **Resource option row**: 4ch number input + flexible description.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `Patient.clinical_record_number` | pseudonymous health-record identifier | Restore readable patient rows; Art. 6(1)(b)/(f), Art. 9 already engaged by spec 011/018. |
| `Appointment.patient_id` | pseudonymous health data | Derive today's patient list; unchanged from spec 018. |

No new personal data is collected, displayed or stored. The clear button only resets local component state; search text is never sent to the backend, logged or echoed in an error.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b)/(f) for scheduling plus Art. 9 for the existing clinical context; this change fixes the display of already-authorized data.
- **Retention**: no new storage; search state is component-local and discarded on reload.
- **Access & audit**: no new endpoint is called; the patients and appointments reads remain the audited ones from specs 005/011/018.
- **Erasure / portability impact**: unchanged; no patient data is cached.
- **Cross-feature exposure**: no patient value in URLs, logs, errors or analytics. The clear button mutates state only.
- **Encryption**: unchanged; HTTPS in transit via the existing deployment.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: With three patients booked today, the Patients view shows three rows each containing a `DEMO-###` string, and no `undefined`.
- **SC-002**: Pressing the X with text present clears the input immediately and restores today's list without a 300 ms wait; focus stays in the search field.
- **SC-003**: Day navigation renders arrow glyphs with catalogued labels and the date centred in a flex row.
- **SC-004**: Resource options render as flex rows with 4ch inputs and full-width descriptions.
- **SC-005**: Catalog parity holds; `node --test` and `npm run build` pass; no dependency or backend change.
- **SC-006**: No patient value appears in any URL, log, error or analytics payload.

## Assumptions

- The blank-row symptom was reproduced from code inspection (spec 018 changed `item_label` from a patient-specific branch to the generic `code`/`name` branch); live browser verification was not possible because the paired browser is offline.
- Arrow glyphs are plain Unicode (`‹` / `›` or `←` / `→`) rendered via a span with `aria-hidden`, with the real label in `aria-label` and `title`; no icon-font dependency.
- Only `AppointmentForm`'s resource picker is restyled; the consumption modal stays as-is per user decision.
- The native `type="search"` clear button is not relied upon; a custom one is provided for consistency.
- Specs are drafted in `/home/edorka/.opencode/plan/` during Plan mode and copied to `specs/020-patients-ui-fixes/` at implementation time.
