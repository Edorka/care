# Tasks: Patients UI and Agenda Layout Fixes

**Branch**: `020-patients-ui-fixes` | **Spec**: spec.md | **Plan**: plan.md

## Setup

- [x] T001 Move the spec, plan and tasks artifacts into `specs/020-patients-ui-fixes/`.

## Implementation

- [x] T002 Add `frontend/src/patient_row_label.js` with a pure `row_label(locale, section, item)` that maps patients to `clinical_record_number`, workers to `name`/specialty and rooms to `code`/`name`.
- [x] T003 Update `frontend/src/ManagementView.jsx` to use `row_label` and add the in-input clear (X) button with synchronous reset of `query`/`debounced_query` and focus return.
- [x] T004 Update `frontend/src/AppointmentsView.jsx` day buttons to arrow glyphs with catalogued `aria-label` and `title`.
- [x] T005 Update `frontend/src/styles.css`: `.day-navigation` flex row, `.patient-search` wrapper + clear button, `.resource-option` 4ch input.
- [x] T006 Add `action.clear_search` to both en/es catalogs in `frontend/src/messages.js`.
- [x] T007 Extend `frontend/test/helpers.test.mjs` with the patient label mapping tests and the new catalog key.

## Verification

- [x] T008 Run `node --test test/helpers.test.mjs` (19 passed) and `npm run build` (succeeded).
- [x] T009 Created PR #16 (https://github.com/Edorka/care/pull/16) from `020-patients-ui-fixes` in `Edorka/care`.

## Constitution Check

- [x] T010 Re-check all five principles after implementation (recorded in plan.md).
