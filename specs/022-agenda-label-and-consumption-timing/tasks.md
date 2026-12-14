# Tasks: Agenda label and consumption timing

**Branch**: `022-agenda-label-and-consumption-timing` | **Spec**: spec.md | **Plan**: plan.md

## Implementation

- [x] T001 Add `specs/022-agenda-label-and-consumption-timing/` with spec, plan and tasks.
- [x] T002 Rename `action.view_all` to `action.agenda` in both catalogs and in `frontend/src/LocalPanel.jsx`.
- [x] T003 Add `is_due(starts_at, now)` to `frontend/src/patients_view_helpers.js` and use it in `frontend/src/AppointmentsView.jsx` to gate the consumption action.
- [x] T004 Add a one-minute tick in `AppointmentsView` so an appointment becoming due appears without a reload.

## Verification

- [x] T005 Cover `is_due` (past, future, exactly now) in `frontend/test/helpers.test.mjs`.
- [x] T006 Run `node --test frontend/test/helpers.test.mjs` and `npm run build`; both green.
- [x] T007 Re-check the constitution principles after implementation (recorded in plan.md).
