# Feature Specification: Agenda label and consumption timing

**Feature Branch**: `022-agenda-label-and-consumption-timing`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: Two fixes on the appointments screen: the clinic button that opens it says "Ver todo" / "View all" instead of "Agenda", and the register-consumption action is offered on appointments that have not started yet.

## User Stories

### User Story 1 – The clinic button says Agenda (Priority: P1)

A worker on the clinic screen finds the day agenda by the name everyone uses for it: the button reads **Agenda** instead of "Ver todo".

**Why this priority**: "Ver todo" describes nothing; the button is the only entry to the appointments screen.

**Independent Test**: the clinic screen shows a button labelled "Agenda" in Spanish and "Agenda" in English, and it still opens the appointments view.

**Acceptance Scenarios**:

1. **Given** the clinic screen, **When** it renders in `es-ES`, **Then** the calendar button reads "Agenda".
2. **Given** the clinic screen, **When** it renders in `en-US` or `en-GB`, **Then** the button reads "Agenda".
3. **Given** the button, **When** a worker activates it, **Then** it navigates to the same appointments route as before.

---

### User Story 2 – Consumption only for an appointment already due (Priority: P1)

A worker sees the register-consumption action on a row only from the appointment's start time onwards; future appointments hide it.

**Why this priority**: stock is consumed when the appointment happens; offering the action early invites registering material against a visit that has not taken place.

**Independent Test**: on a day with one appointment in the past and one later today, only the past row shows the consumption action; when the clock passes the second start time the action appears without reloading.

**Acceptance Scenarios**:

1. **Given** an appointment whose `starts_at` is before now, **When** its row renders, **Then** the consumption action is present.
2. **Given** an appointment whose `starts_at` is in the future, **When** its row renders, **Then** the consumption action is absent; edit and delete stay.
3. **Given** an appointment due later today and an open view, **When** its start time passes, **Then** the action appears within a minute without reloading.
4. **Given** a past day, **Then** every row shows the action; **given** a future day, **then** none does.
5. **Given** the action is hidden, **Then** no request is made for that appointment's consumptions.

### Edge Cases

- An appointment starting exactly now counts as due.
- Timezone: `starts_at` carries an offset; the comparison uses absolute instants, so the local clock setting does not change the outcome.
- The minute tick lives only while the view is mounted and is cleared on unmount.
- Edit, delete, the day navigation and the room grouping are untouched.

## Requirements

### Functional Requirements

- **FR-001**: The clinic button MUST read "Agenda" in every catalog, replacing the `action.view_all` text.
- **FR-002**: The appointments row MUST render the consumption action only when `starts_at` is at or before the current time.
- **FR-003**: The view MUST re-evaluate due-ness at most once a minute while mounted, so a due appointment appears without a reload.
- **FR-004**: The due comparison MUST be a pure helper covered by `node --test`.
- **FR-005**: No backend, route, dependency, migration or persisted data change.
- **FR-006**: `node --test` and `npm run build` MUST pass and catalog parity MUST hold.

### Key Entities

- **Appointment row**: `starts_at` (ISO instant) decides whether the consumption action renders.
- **Catalog key**: `action.agenda` replaces `action.view_all`.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| Appointment start time | scheduling data tied to a patient | Decide when stock may be registered; already displayed in the row. | |

No new data is collected, stored, transmitted or logged; the comparison happens in the browser against data already on screen.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b)/(f) scheduling; Art. 9 already engaged by the appointment view and unchanged.
- **Retention**: nothing new persisted.
- **Access & audit**: unchanged; hiding the action removes no audit record and adds no read.
- **Erasure / portability impact**: none.
- **Cross-feature exposure**: no value in URLs, logs, errors or analytics; one label and one visibility condition.
- **Encryption**: unchanged.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: A worker reaches the agenda from a button named "Agenda".
- **SC-002**: No future appointment offers the consumption action; no due appointment hides it.
- **SC-003**: API requests from the view are unchanged in number and shape.
- **SC-004**: `node --test` and `npm run build` pass with no new dependency.

## Assumptions

- "Ya es el momento de la cita" means the appointment start time has been reached, not that it has ended.
- Appointments last 30 minutes in the demo; no end-time logic is introduced.
