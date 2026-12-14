# Tasks: Patients View and Day Navigation

**Branch**: `018-patients-view` | **Spec**: spec.md | **Plan**: plan.md

## Setup

- [x] T001 Move the spec, plan and tasks artifacts into `specs/018-patients-view/`.

## Implementation

- [x] T002 Add `frontend/src/patients_view_helpers.js` with pure `search_patients`, `utc_day` and `shift_day`.
- [x] T003 Update `frontend/src/ManagementView.jsx`: derive today's patients from appointments, add 300 ms debounced search that overrides the today filter, move add form below list.
- [x] T004 Update `frontend/src/AppointmentsView.jsx`: day cursor, prev/next controls, group appointments by room, reload current day after mutations.
- [x] T005 Update `frontend/src/LocalPanel.jsx` button label via `action.view_all`.
- [x] T006 Update `frontend/src/messages.js`: change `placeholder.patients`; add `action.view_all`, `field.search_patients`, `action.prev_day`, `action.next_day`, `placeholder.no_matching_patients` in en/es.
- [x] T007 Extend `frontend/test/helpers.test.mjs`: catalog parity (already present), pure helper tests for search and day arithmetic, title text.

## Verification

- [x] T008 Run `node --test test/helpers.test.mjs` (15 passed) and `npm run build` (succeeded). Browser verification was attempted but the paired browser was offline; left to the operator.
- [x] T009 Created GitHub issue #13 and PR #14 (https://github.com/Edorka/care/pull/14) from `018-patients-view` in `Edorka/care`.

## Constitution Check

- [x] T010 Re-check all five principles after implementation (recorded in plan.md).

## Review follow-up (PR #14)

- [x] T011 Fix empty agenda: derive the empty state from `groups.length === 0` and keep appointments whose room no longer exists in an "Other" section (`group_by_room`).
- [x] T012 Fix fast day switching: discard stale responses with a `day` ref and clear rows when the day changes.
- [x] T013 Extract `group_by_room` to the helpers module and add `node:test` coverage for grouping, ordering and orphaned rooms (17 tests total).
- [x] T014 Document the UTC-day shortcut for "today" in the spec; browser verification remains pending (paired browser offline).
