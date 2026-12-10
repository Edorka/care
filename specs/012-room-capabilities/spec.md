# Feature Specification: Room Capabilities and Frontend Refinement

**Feature Branch**: `012-room-capabilities`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: Remove every agenda list from the frontend; place the booking date after the procedure; add a searchable multi-checkbox room-capability editor that records which procedures a room can support and filters room choices at booking time; show the demo disclaimer at the bottom of the clinic panel and before the submit buttons on login/register, with a small GitHub link and `0.85em` text.

## User Stories

### User Story 1 – No agenda lists (Priority: P1)

Views no longer show a list of the day's appointments at the bottom.

**Why this priority**: it is a direct, visible removal requested by the user, with no data impact.

**Independent Test**: no `AgendaPanel` component or `agenda` section is rendered in any frontend view.

**Acceptance Scenarios**:

1. **Given** any view that previously ended with an agenda list, **When** it renders, **Then** no appointment rows appear.

### User Story 2 – Date after procedure (Priority: P1)

The new-appointment form places the date/time field directly after the procedure field.

**Why this priority**: small but explicit ordering requirement for the booking flow.

**Independent Test**: the appointment form renders fields in order patient, procedure, date, worker, room.

### User Story 3 – Room capabilities (Priority: P1)

An owner configures, per room, which procedure types that room supports using a search box and multi-checkboxes; the capability is persisted and used to filter room options when booking an appointment.

**Why this priority**: it is the new data model and the main feature of this change.

**Independent Test**: `PUT /clinic/locals/{url_name}/rooms/{room_id}/capabilities` persists procedure IDs; `GET` returns them; the appointment form offers only capable rooms for a chosen procedure.

**Acceptance Scenarios**:

1. **Given** a room and several procedure types, **When** the owner searches a procedure name, **Then** only matching checkboxes are shown.
2. **Given** checked procedures, **When** the selection is saved, **Then** a later GET returns exactly those procedure IDs.
3. **Given** a procedure is selected in the booking form, **When** rooms are listed, **Then** only rooms marked capable for it are offered.
4. **Given** a room has no capabilities recorded, **When** any procedure is selected, **Then** it remains selectable (unrestricted), so existing rooms keep working.
5. **Given** a request for another local's room, **When** capabilities are read or written, **Then** 404 is returned.

### User Story 4 – Disclaimer placement and GitHub link (Priority: P2)

The demo notice appears at the bottom of the clinic panel and immediately before the submit button on login and register, in `0.85em` text with a minimal GitHub icon linking to the repository.

**Why this priority**: presentation-only change; no clinical risk.

**Independent Test**: login and register show the notice before the button (once), the clinic view shows it at the panel bottom, and all three show a working icon link.

## Edge Cases

- No procedure types exist: search shows an empty state and capability selection is empty.
- All procedure types deselected: capabilities are cleared (empty means unrestricted, not "incompatible").
- Procedure changed in booking form after a room was chosen: room selection resets if it is no longer capable.

## Requirements

### Functional Requirements

- **FR-001**: System MUST stop rendering every appointment list (`AgendaPanel`) in all frontend views.
- **FR-002**: System MUST render the date/time field after the procedure field in the appointment form.
- **FR-003**: System MUST persist a room-to-procedure capability relation scoped to a local.
- **FR-004**: System MUST expose GET and PUT endpoints for a room's capabilities, scoped to the local and owner-only for writes.
- **FR-005**: System MUST provide a searchable multi-checkbox UI to edit a room's capabilities.
- **FR-006**: System MUST filter booking-form room options to rooms capable of the selected procedure, treating empty capability sets as unrestricted.
- **FR-007**: System MUST place the demo notice at the panel bottom on the clinic view and before the submit button on login/register, at `0.85em`, with a GitHub icon link to `https://github.com/Edorka/care`.

### Key Entities

- **RoomCapability**: associates a room with a procedure type it can support; belongs to a local; no patient data.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| none | — | Room capabilities are non-clinical configuration; no patient or health data is stored, logged, or exposed. |

### Processing Rules

- **Purpose & lawful basis**: configuration of clinical resources; no special-category data is processed.
- **Retention**: capabilities live with the room and are deleted with it (cascade).
- **Access & audit**: reads are available to authenticated users; writes are owner-only; no audit event is required because no clinical or personal data is accessed.
- **Erasure / portability impact**: deleting a local cascades capabilities; no patient data is involved.
- **Cross-feature exposure**: no patient data appears in URLs, logs, errors, or the capability responses.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: No appointment list renders in any view.
- **SC-002**: Booking form field order is patient, procedure, date, worker, room.
- **SC-003**: Capability selection round-trips through GET/PUT exactly.
- **SC-004**: Only capable rooms are offered for a procedure; unrestricted rooms remain available.
- **SC-005**: All three views show the notice with the requested placement, size, and GitHub link.

## Assumptions

- "No capabilities" means unrestricted, so existing rooms remain bookable.
- Backend booking validation is unchanged; filtering is frontend-only.
- Repository URL comes from the current `origin` remote.
