# Tasks: Appointments show the worker, not the room

**Branch**: `021-appointments-worker-column` | **Spec**: spec.md | **Plan**: plan.md

## Implementation

- [x] T001 Add `specs/021-appointments-worker-column/` with spec, plan and tasks.
- [x] T002 Replace `table.room` with `table.worker` in both catalogs and delete the unused room key in `frontend/src/messages.js`.
- [x] T003 In `frontend/src/AppointmentsView.jsx`, replace the Room header and cell with the worker name resolved from `sources.workers`, leaving the room grouping untouched.

## Verification

- [x] T004 Run `node --test frontend/test/helpers.test.mjs` (catalog parity) and `npm run build`; both green.
- [x] T005 Re-check the constitution principles after implementation (recorded in plan.md).
