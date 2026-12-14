# Feature Specification: Appointments show the worker, not the room

**Feature Branch**: `021-appointments-worker-column`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: The grouped agenda repeats the room in every row while hiding who performs the appointment: "en Appointments se está poniendo Sala que es redundante pero no el nombre del trabajador".

## User Stories

### User Story 1 – Each appointment row names the worker (Priority: P1)

A worker opens Appointments and reads, for every appointment, who performs it; the room column is gone because the room is already the section heading above the table.

**Why this priority**: the grouped layout from spec 018 made the Room cell redundant and left out the one piece of information a worker needs to prepare the day — the dentist or hygienist who attends the appointment.

**Independent Test**: with two rooms and both a dentist and a hygienist booked, each row shows the worker's name and no room cell, while the room names remain as section headings.

**Acceptance Scenarios**:

1. **Given** appointments whose workers are a dentist and a hygienist, **When** the appointments view renders, **Then** every row shows the worker's `name` resolved from the already-loaded workers source.
2. **Given** the grouped tables, **Then** no `table.room` header or room cell is rendered; the room appears only in the section heading.
3. **Given** two rooms with appointments, **When** the day renders, **Then** the authority grouping from spec 018 is unchanged: one section per room, rows ordered by `starts_at`.
4. **Given** an appointment whose `worker_id` is not in the loaded workers, **Then** the cell is empty and the string `undefined` never appears.
5. **Given** the English and Spanish catalogs, **Then** the new header resolves from both and catalog parity holds.
6. **Given** the appointment create, edit, delete and register-consumption flows, **Then** they keep working with no new request and no backend change.

### Edge Cases

- A deactivated or missing worker leaves the cell empty, the same way the existing `label_for` behaves for the other columns; no fallback text is invented.
- An appointment whose room is missing from the room source still renders under the fallback group introduced for spec 018.
- Worker names are stored data, not translated text; switching locale changes only the header.
- The day navigation, the time format and the remaining columns stay exactly as they are.

## Requirements

### Functional Requirements

- **FR-001**: The appointments table MUST replace the Room column with a Worker column, headed by a catalogued `table.worker` key.
- **FR-002**: The Worker cell MUST resolve the appointment's `worker_id` against the already-loaded `sources.workers` (`name`), with no additional request.
- **FR-003**: The per-room grouping and ordering MUST stay as implemented for spec 018.
- **FR-004**: `table.worker` MUST exist in the `en` and `es` catalogs and the unused `table.room` key MUST be removed from both.
- **FR-005**: System MUST NOT change the backend, routes, migrations, persisted data, dependencies or the patients view.
- **FR-006**: `node --test` and `npm run build` MUST pass; catalog parity MUST hold.

### Key Entities

- **Appointment row**: time, patient, procedure, worker name, actions.
- **Worker label source**: the `workers` list already fetched by the view, keyed by `id`, carrying `name`.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| Worker name | staff identifier, not patient data | Show who performs the appointment; already staff data from the worker catalog, synthetic in the demo. |
| Patient clinical record number | pseudonymous health identifier | Unchanged from specs 011/018; already displayed in the same row. |

No new personal data is collected, stored or transmitted; the worker name was already loaded by the view for the appointment form.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b)/(f) scheduling; Art. 9 already engaged by the appointment context and unchanged.
- **Retention**: no new storage; the name is rendered from the existing workers source.
- **Access & audit**: no new endpoint or read; the appointments read stays the audited one.
- **Erasure / portability impact**: unchanged; nothing new is persisted.
- **Cross-feature exposure**: no patient or worker value in URLs, logs, errors or analytics; the change is a table cell.
- **Encryption**: unchanged; HTTPS in transit via the existing deployment.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: Every appointment row shows the worker's name; no row shows a room cell.
- **SC-002**: The number and shape of API requests sent by the view is unchanged.
- **SC-003**: Catalog parity holds and the new header renders in both locales.
- **SC-004**: `node --test` and `npm run build` pass with no new dependency.

## Assumptions

- `sources.workers` is already fetched by `AppointmentsView` (specs 011/013) and carries `id` and `name`.
- The room name in the section heading is enough context; workers do not need the room repeated per row.
- The grouped layout and day navigation from spec 018 are kept; only the column set changes.
