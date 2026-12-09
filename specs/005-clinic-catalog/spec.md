# Feature Specification: Clinic Local Catalogue

**Feature Branch**: `005-clinic-catalog`  
**Created**: 2026-12-09  
**Status**: Approved  
**Input**: Add patients, rooms, resources, procedure types and personnel (workers) to a clinic local, so appointments can be created in a follow-up feature. Resources are physical scannable packages with a reception date, an optional due date and all package information stored; procedure types declare the equipment, resource categories and worker specialties they require.

## User Stories

### User Story 1 – Register a pseudonymous patient (Priority: P1)

A clinic worker creates a patient record holding only an opaque clinical record number, with no name or contact data.

**Why this priority**: the patient is the first special-category (Art. 9) entity in the system, so its privacy shape governs every other catalogue endpoint.

**Independent Test**: `POST` a patient under a local returns the record; the response, audit trail, logs and errors contain no identifying value, and an audit event records the write.

**Acceptance Scenarios**:

1. **Given** an authenticated owner of the clinic, **When** a patient is created with a clinical record number, **Then** a 201 returns `id`, `local_id`, `clinical_record_number`, `created_at` and nothing else.
2. **Given** a clinical read or write, **Then** exactly one audit event is emitted with actor id (token `sub`), action, entity type, entity id and UTC timestamp, and no patient value.
3. **Given** a blank or duplicate-in-local clinical record number, **Then** a translated `invalid_clinical_record_number` or `clinical_record_number_exists` error is returned.
4. **Given** a request for a patient from another local or another clinic, **Then** a translated 404 `patient_not_found` is returned.

### User Story 2 – Manage rooms (Priority: P1)

A clinic worker maintains the rooms of a local.

**Why this priority**: rooms are the simplest catalogue entity and establish the local-scoped CRUD pattern reused by the rest.

**Independent Test**: room create/list/get/update/delete round-trips under one local and is invisible from another local.

**Acceptance Scenarios**:

1. **Given** a local, **When** a room is created with `code`, `name`, **Then** it is stored with `active=true`.
2. **Given** two rooms, **Then** list returns them ordered by `code`.
3. **Given** a room of local A and a request using local B's id, **Then** `room_not_found` is returned.
4. **Given** a duplicate `code` in the same local, **Then** `room_code_exists` is returned; the same code in a different local is allowed.

### User Story 3 – Receive scannable resources (Priority: P1)

A clinic worker registers a physical package as a resource with a barcode, reception date, optional due date and the full package information.

**Why this priority**: resources carry the dates and scannable identity that procedure requirements and future appointment availability depend on.

**Independent Test**: a resource round-trips with `barcode`, `reception_date`, `due_date`, `category` and every field of `package_info`; a second resource with the same barcode is rejected.

**Acceptance Scenarios**:

1. **Given** a package with name, lot, supplier and contents, **When** received with a barcode and `reception_date`, **Then** all package fields are stored verbatim in `package_info` and returned unchanged.
2. **Given** no `due_date`, **Then** it is `null`; given a `due_date`, **Then** it is stored as a date.
3. **Given** a `due_date` earlier than `reception_date`, **Then** `invalid_resource_dates` is returned.
4. **Given** a duplicate `barcode` anywhere in the system, **Then** `barcode_exists` is returned.
5. **Given** a resource whose `due_date` has passed, **Then** it is still readable and listable; availability decisions are deferred to feature 006.
6. **Given** a `category` code not in `ResourceCategory`, **Then** `invalid_resource_category` is returned.

### User Story 4 – Maintain workers with a specialty (Priority: P1)

A clinic worker maintains personnel, each with a specialty from a fixed enum.

**Why this priority**: procedure types declare required specialties, so the enum must exist before requirements can be validated.

**Independent Test**: a worker with specialty `DENTIST` round-trips; an unknown specialty is rejected; the optional `user_id` link is stored when supplied.

**Acceptance Scenarios**:

1. **Given** specialties `ADMINISTRATIVE`, `AUXILIAR`, `ORTHODONTIST`, `DENTIST`, **When** a worker is created with one of them, **Then** the code is stored and returned.
2. **Given** any other specialty string, **Then** `invalid_specialty` is returned.
3. **Given** no `user_id`, **Then** it is `null`; given a `user_id`, **Then** it is stored as a nullable reference with no account lookup.
4. **Given** a worker of local A requested through local B, **Then** `worker_not_found` is returned.
5. **Given** any user-facing rendering of a specialty, **Then** its label resolves from the en/es catalogs.

### User Story 5 – Define procedure types and their requirements (Priority: P1)

A clinic worker defines a procedure type with a duration and the equipment, resource categories and worker specialties it requires.

**Why this priority**: this is the static requirement declaration that feature 006 uses to build appointments.

**Independent Test**: a procedure type round-trips with all three requirement lists; unknown resource categories or specialties are rejected.

**Acceptance Scenarios**:

1. **Given** a procedure type with `duration_minutes`, `required_specialties`, `required_resource_categories` and `required_equipment`, **Then** all are stored and returned.
2. **Given** an empty requirement list, **Then** it is accepted and returned as `[]`.
3. **Given** a specialty or resource category code outside the enums, **Then** `invalid_specialty` or `invalid_resource_category` is returned.
4. **Given** `duration_minutes` of 0 or less, **Then** `invalid_duration` is returned.
5. **Given** a duplicate `code` in the same local, **Then** `procedure_code_exists` is returned.
6. **Given** a request asking which resources are free during a time slot, **Then** no such endpoint exists in this feature; availability is deferred to feature 006.

### User Story 6 – Resolve issued tokens against the user store (Priority: P1)

Every authenticated request verifies that the token's subject is still an active user.

**Why this priority**: feature 004 documented a shortcut to resolve "when clinical data exists"; clinical data now exists, so deactivation and erasure must take effect immediately.

**Independent Test**: after deactivating a user, their still-valid access token is rejected with 401 on a catalogue endpoint.

**Acceptance Scenarios**:

1. **Given** an active user's token, **Then** catalogue routes accept it.
2. **Given** a deactivated or erased user with a non-expired token, **Then** a translated 401 `unauthorized` is returned.
3. **Given** the check, **Then** no email or user name appears in logs or errors.

## Edge Cases

- Every catalogue operation is scoped by both `clinic_id` and `local_id`; a mismatch returns the entity's own `*_not_found` id, never a 403 that would reveal existence.
- Deleting a clinic cascades to locals and therefore to all catalogue rows; deleting a local cascades to its catalogue rows.
- `package_info` is an opaque JSON object: no schema is imposed beyond being a JSON object, so "all the info the package has" is preserved without a migration per supplier.
- `due_date` is a date, not a timestamp; `reception_date` is a date; `created_at` values are UTC ISO strings.
- `barcode` is unique globally, not per local, because a scanned code must resolve unambiguously.
- `required_equipment` holds free-form equipment codes as strings; equipment is not a separate entity in this feature.
- A `Worker.user_id` that points to no existing user is accepted in this feature; no referential integrity is asserted until staff accounts exist.
- Blank `code`, `name`, `barcode` and `clinical_record_number` values are rejected after trimming.
- `due_date` equal to `reception_date` is valid.
- No barcode-scan lookup endpoint, no availability query, no appointment entity and no frontend views exist in this feature.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add `Patient`, `Room`, `Resource`, `ProcedureType` and `Worker` domain entities, each carrying `id: UUID` and `local_id: UUID`, with no framework or ORM imports.
- **FR-002**: `Patient` MUST carry only `clinical_record_number` (non-empty, unique per local) and `created_at`; no name, contact, address, birth date or clinical note field is permitted in this feature.
- **FR-003**: `Room` MUST carry `code`, `name`, `active`, with `code` unique per local.
- **FR-004**: `Resource` MUST carry a globally unique `barcode`, `category: ResourceCategory`, `package_info: dict`, `reception_date: date` and `due_date: date | None`. `due_date` MUST NOT precede `reception_date`.
- **FR-005**: `Resource.package_info` MUST store the complete package information supplied at reception as a JSON object and return it unchanged.
- **FR-006**: `ResourceCategory` MUST be a `StrEnum` with `CONSUMABLE`, `INSTRUMENT`, `EQUIPMENT`, `MATERIAL`.
- **FR-007**: `Worker` MUST carry `name`, `specialty: WorkerSpecialty`, `active` and an optional `user_id: UUID | None`. No endpoint in this feature creates or modifies a `User`.
- **FR-008**: `WorkerSpecialty` MUST be a `StrEnum` with `ADMINISTRATIVE`, `AUXILIAR`, `ORTHODONTIST`, `DENTIST`.
- **FR-009**: `ProcedureType` MUST carry `code`, `name`, `duration_minutes: int > 0`, `required_specialties: list[WorkerSpecialty]`, `required_resource_categories: list[ResourceCategory]` and `required_equipment: list[str]`, with `code` unique per local.
- **FR-010**: Procedure requirements MUST be static declarations only; the system MUST NOT compute or expose time-slot availability in this feature.
- **FR-011**: System MUST expose local-scoped CRUD endpoints for all five entities under `/clinics/{clinic_id}/locals/{local_id}/...`, requiring an authenticated principal on reads and `role=owner` plus matching `clinic_id` on mutations, consistent with feature 004.
- **FR-012**: Every repository method MUST filter by `local_id`, and the HTTP layer MUST reject a `local_id` not belonging to the path's `clinic_id` with `local_not_found`.
- **FR-013**: System MUST emit an audit event for every clinical read and write (all `Patient` operations) containing actor id, action, entity type, entity id and UTC timestamp, and MUST NOT contain `clinical_record_number` or any patient value.
- **FR-014**: System MUST add an `AuditEventRepository` port in `application/` and a SQL adapter in `infrastructure/persistence/`; domain and application MUST NOT import SQLAlchemy.
- **FR-015**: System MUST verify on every authenticated request that the token's `sub` resolves to an active user via the existing `UserLookup` port, removing the feature 004 `shortcut:` in `app.py`.
- **FR-016**: All new semantic errors MUST use stable `message_id`s added to both `en` and `es` catalogs: `patient_not_found`, `room_not_found`, `resource_not_found`, `procedure_not_found`, `worker_not_found`, `invalid_clinical_record_number`, `clinical_record_number_exists`, `room_code_exists`, `procedure_code_exists`, `barcode_exists`, `invalid_resource_dates`, `invalid_resource_category`, `invalid_specialty`, `invalid_duration`, `invalid_package_info`, `empty_code`.
- **FR-017**: Specialty and resource category values MUST be stored as codes; their display labels MUST resolve from the message catalogs, and adding a locale MUST require only a new catalog.
- **FR-018**: System MUST add Alembic migration `0004` creating the five catalogue tables plus `audit_events`, with `local_id` foreign keys `ON DELETE CASCADE` and a unique constraint on `resources.barcode`.
- **FR-019**: System MUST NOT add any new third-party dependency.
- **FR-020**: System MUST NOT add an `Appointment` entity, appointment endpoints, availability endpoints, barcode-scan endpoints, staff-account creation or frontend views.

### Key Entities

- **Patient**: a pseudonymous clinical record identified by an opaque record number; the only Art. 9 entity in this feature.
- **Room**: a physical room in a local, identified by a local-unique code.
- **Resource**: a physical scannable package instance with reception and optional expiry dates and a stored snapshot of all package information.
- **ProcedureType**: a kind of procedure with a duration and static requirements for equipment, resource categories and worker specialties.
- **Worker**: a schedulable person in a local with a specialty and an optional future link to a user account.
- **AuditEvent**: an immutable record of a clinical read or write, holding only pseudonymous references.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `Patient.clinical_record_number` | pseudonymous ID, linked to health data | Identify the clinical record for future appointments; Art. 9(2)(h) provision of health care. Opaque code carries no name or contact data. |
| `Patient.created_at` | metadata | Record when the clinical relationship started; Art. 9(2)(h). |
| `Worker.name` | staff contact data (not patient data) | Name a schedulable person; Art. 6(1)(b) staff management. No patient data. |
| `Worker.user_id` | pseudonymous staff ID | Optional future link to an account; Art. 6(1)(b). |
| `AuditEvent.actor_id` | pseudonymous staff ID | Attribute clinical access; Art. 9(2)(h) + accountability Art. 5(2). |
| `Room`, `Resource`, `ProcedureType` fields | non-personal operational data | Describe premises and supplies; outside GDPR material scope. |

No patient name, contact, address, birth date, diagnosis, note or image is collected in this feature. Data minimization (Art. 5(1)(c)) is satisfied by storing only an opaque record number.

### Processing Rules

- **Purpose & lawful basis**: Art. 9(2)(h) — provision of health care, with Art. 6(1)(b) for staff data. Records exist solely to enable future appointment creation; no other processing is permitted.
- **Retention**: patient rows are retained with their local and deleted on cascade when the local or clinic is erased. Audit events outlive the patient row but hold no patient value, so they remain outside erasure scope. No separate retention timer exists in this feature.
- **Access & audit**: reads require any authenticated active user; mutations require the owning `owner`. Every `Patient` create, list, get, update and delete emits exactly one audit event with `actor_id` from the token `sub`, `action`, `entity_type="patient"`, `entity_id` and UTC `occurred_at`. Audit rows are append-only; there is no update or delete path. No audit event stores `clinical_record_number`.
- **Erasure / portability impact**: Art. 17 erasure is implemented by deleting the patient row (no identifying data to scrub beyond the opaque number). Art. 20 portability is satisfied by the patient read endpoint returning all stored patient fields. Erasure of a `User` immediately invalidates that user's tokens through FR-015, so an erased staff member cannot keep reading clinical data.
- **Cross-feature exposure**: no patient identifier appears in any URL (patient `id` is a path parameter, but the opaque `clinical_record_number` never is), log, error body, analytics or audit payload. Error responses carry stable `message_id`s only; the structural validation handler continues to return `loc`/`type` only. `package_info` is operational data and MUST NOT be used to smuggle patient information.
- **Encryption**: no identifying patient data is stored, so field-level encryption is not required by this feature. Encryption in transit is enforced by the existing production HTTPS requirement. `shortcut:` when patient names or contact data are added in feature 006, field-level encryption at rest with a key from the environment becomes mandatory before any production use; the demo frontend notice is not a technical control.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: All five entities round-trip through create, list, get, update and delete under the correct local.
- **SC-002**: Every catalogue entity of local A is invisible (404) when requested through local B or a different clinic.
- **SC-003**: `alembic upgrade head` from revision `0003` produces the five catalogue tables plus `audit_events` with the `barcode` unique constraint and cascading `local_id` foreign keys.
- **SC-004**: No response, log, error or audit row contains a `clinical_record_number`; every patient operation produces exactly one audit event.
- **SC-005**: A deactivated user's still-valid token is rejected with 401 on a catalogue route.
- **SC-006**: All new error ids resolve in both `en` and `es`; no hardcoded user-facing string exists in the new code.
- **SC-007**: Duplicate `barcode`, `code` and `clinical_record_number` values are rejected with translated errors; per-local uniqueness is preserved.
- **SC-008**: `due_date` before `reception_date`, non-positive durations, unknown enum codes and non-object `package_info` are rejected.
- **SC-009**: The full existing test suite stays green and no new dependency is added.
- **SC-010**: No appointment, availability or scan endpoint exists in the OpenAPI schema.

## Assumptions

- "Resources" means physical package instances, not resource types; resource *categories* are the enum used by procedure requirements.
- "Available during that time" is interpreted as a static requirement declaration in this feature; slot-level conflict detection is feature 006.
- "Personnel" is a `Worker` entity with a specialty enum and an optional `user_id`; the user link is intentionally unused in this feature and no staff accounts are created.
- `package_info` is an unconstrained JSON object; its keys are supplier-specific and are never interpreted by the backend.
- `required_equipment` is a list of code strings rather than a sixth entity; equipment with its own barcode can be received as a `Resource` with category `EQUIPMENT`.
- Patients are deliberately pseudonymous in this feature to satisfy the constitution without introducing a crypto adapter; identifying fields arrive with feature 006 alongside encryption at rest.
- Audit events are stored in the same database as the catalogue, in an append-only table with no ORM update path.
- The `shortcut:` in `app.py:114` is resolved by FR-015 rather than carried forward.
