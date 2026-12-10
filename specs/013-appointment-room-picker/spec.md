# Feature Specification: Appointment Room Picker and Editing

**Feature Branch**: `013-appointment-room-picker`
**Created**: 2026-12-10
**Status**: Draft
**Input**: Replace the room dropdown in the appointment form with single-select checkboxes that show suitability (forbidden icon for incompatible procedure, crossed box for busy time), grey out unavailable rooms, reload availability after a 1-second debounce on procedure/time change, add prev/next controls that shift time by the procedure duration, and add full appointment editing.

## User Stories

### User Story 1 – Room checkbox picker with suitability icons (P1)

When creating or editing an appointment, the user picks one room from a checkbox list. Rooms that cannot host the selected procedure or are busy at the chosen time are greyed out with a forbidden icon (procedure mismatch) or crossed-box icon (time taken).

**Why this priority**: it is the core UX change requested.

**Independent Test**: with two rooms, one capable and one not, only the capable one is selectable and the other shows the forbidden icon.

**Acceptance Scenarios**:
1. **Given** a room with no matching procedure capability, **When** the procedure is selected, **Then** that room is disabled with a forbidden icon.
2. **Given** a room already booked overlapping the chosen interval, **When** the time is set, **Then** that room is disabled with a crossed-box icon.
3. **Given** both reasons, **Then** the forbidden icon takes precedence.
4. **Given** a room with no capability data, **When** any procedure is selected, **Then** it stays selectable.

### User Story 2 – Debounced availability reload (P1)

Changing procedure or time starts a 1-second debounce. The list stays mounted and fades smoothly; availability is refetched and invalid selections are cleared.

**Why this priority**: avoids a request per keystroke and meets the explicit debounce requirement.

**Independent Test**: typing a new time causes exactly one `GET /appointments?date=...` after 1 second of inactivity.

**Acceptance Scenarios**:
1. **Given** repeated time changes within 1 second, **When** the timer resets, **Then** only one fetch fires after the last change.
2. **Given** a selected room becomes busy after the reload, **When** availability resolves, **Then** it is unchecked with a transition.
3. **Given** procedure changes, **When** a selected room becomes incompatible, **Then** it is unchecked immediately.

### User Story 3 – Prev/next time controls (P2)

Buttons beside the datetime field move the start by the selected procedure's duration.

**Independent Test**: with a 30-minute procedure, next moves 09:00 → 09:30 and prev returns to 09:00.

### User Story 4 – Appointment editing (P1)

The user can edit an existing appointment via a dedicated edit view reached from a link in the booking confirmation.

**Independent Test**: `PATCH /appointments/{id}` updates fields, returns 200, rejects overlaps with other appointments, emits an `update` audit event.

## Edge Cases

- No procedure selected yet: all rooms enabled, no icons.
- Empty datetime: no busy computation.
- Both reasons: forbidden wins.
- Editing the same appointment: overlap check excludes itself.

## Requirements

### Functional Requirements

- **FR-001**: Room picker MUST be single-select checkboxes with forbidden/crossed-box icons.
- **FR-002**: Availability MUST be debounced 1s and smoothly clear invalid selections.
- **FR-003**: Prev/next MUST shift by procedure duration.
- **FR-004**: System MUST support PATCH update with overlap recheck excluding self and audit event.
- **FR-005**: Edit view MUST be reachable via a link shown after successful booking.

### Key Entities

- **Appointment**: existing entity; update reuses `overlaps` and `ensure_start`.

## Privacy & Data Protection (MANDATORY)

### Personal Data Inventory

| Data element | Category | Why needed |
|---|---|---|
| patient_id in GET /appointments | health identifier | Already exists; reused for availability; never logged or exposed beyond authenticated client. |

### Processing Rules

- Purpose: booking configuration; no new patient data stored.
- Audit: `update` event on PATCH, no patient value.
- Erasure: unchanged.
- Cross-feature exposure: no patient data in logs/URLs/new errors.

## Success Criteria

- SC-001: Only suitable, free rooms selectable with correct icons.
- SC-002: One availability fetch per 1s idle period.
- SC-003: Prev/next steps by procedure duration.
- SC-004: PATCH updates correctly with audit.

## Assumptions

- Single room per appointment (checkbox behaves as radio).
- Reuse GET /appointments?date for availability (approved).
- Edit entry point is booking-confirmation link only.
