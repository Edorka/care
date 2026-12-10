# Tasks: Appointment Room Picker and Editing

## Phase 1: Backend
- [ ] T001 Add `save` to AppointmentRepository port + SQL adapter
- [ ] T002 Add `update_appointment` use case with overlap excluding self and audit
- [ ] T003 Add AppointmentUpdate schema + PATCH route

## Phase 2: Frontend
- [ ] T004 Extract AppointmentForm.jsx with checkbox room picker, debounced availability, icons, prev/next
- [ ] T005 Add AppointmentView.jsx edit view + route
- [ ] T006 Add confirmation edit link in AppointmentsView
- [ ] T007 Add Icon.jsx forbid/box-cross paths
- [ ] T008 Add catalog keys en/es
- [ ] T009 Add CSS for room options, transitions, icons

## Phase 3: Tests & verification
- [ ] T010 Unit + integration tests for PATCH
- [ ] T011 Run pytest, node:test, build, browser check
