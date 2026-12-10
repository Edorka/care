# Feature Specification: Appointments Table and Modal Forms

**Feature Branch**: `014-appointments-table-modal`
**Created**: 2026-12-10
**Status**: Draft
**Input**: Replace the booking-confirmation edit link with an appointments table (final column with erase/edit icons), add a create-appointment button with a plus icon, and show create/edit forms in a modal.

## User Stories

### User Story 1 – Appointments table (P1)

The appointments view lists existing appointments in a table; the last column has edit and delete icons.

**Independent Test**: with two appointments, two rows render with time, procedure, room, and edit/delete buttons.

### User Story 2 – Create button and modal forms (P1)

A create-appointment button with a plus icon opens the create form in a modal; the edit icon opens the edit form in the same modal.

**Independent Test**: clicking create opens the modal with an empty form; clicking edit opens it pre-filled.

### User Story 3 – Delete (P2)

The erase icon deletes the appointment after confirmation and refreshes the table.

## Edge Cases

- No appointments: empty state.
- Delete failure: status message, row stays.
- Modal close without saving: no changes.

## Requirements

- FR-001: table with final edit/delete column
- FR-002: create button with plus icon opening modal
- FR-003: modal hosts create and edit forms
- FR-004: delete via DELETE endpoint with confirmation

## Privacy & Data Protection

No new patient data; table shows clinical record numbers already returned by the authenticated endpoint. No patient data in logs/URLs.

## Success Criteria

- SC-001: edit/delete icons per row
- SC-002: modal opens for create/edit
- SC-003: delete refreshes table

## Assumptions

- Reuse existing GET/PATCH/DELETE endpoints.
- Modal is in-page (no route change); keep `/appointments/:id` route as a fallback? No — remove it, edit via modal only.
