# Feature Specification: Clinic Catalog

**Feature Branch**: `001-clinic-catalog`
**Created**: 2026-12-09
**Status**: Approved
**Input**: Create an entity for the clinic's data (name, corporative color) and another for the clinic's local (name, telephone), one clinic may have several locals. CRUD endpoints.

## User Stories

### User Story 1 – Manage clinics (Priority: P1)

A back-office operator creates, reads, updates and deletes clinics with a name and a corporate brand color.

**Why this priority**: every later feature (staff, patients, appointments) hangs off a clinic.

**Independent Test**: full clinic CRUD over the REST API with brand-color validation, no locals involved.

**Acceptance Scenarios**:

1. **Given** no clinics, **When** a clinic is created with name "Sonrisas" and color "#0F8B8D", **Then** it is listed with a stable id.
2. **Given** an existing clinic, **When** its name or color is changed, **Then** subsequent reads return the new values.
3. **Given** a request with color "red" or "#12345", **When** validated, **Then** it is rejected with a translated 422 error.
4. **Given** a deleted clinic, **When** it is read, **Then** the API answers 404 with a translated message.

---

### User Story 2 – Manage clinic locals (Priority: P2)

A back-office operator manages any number of locals (name, telephone) per clinic.

**Why this priority**: most clinics start with one local, but growth to several must need no redesign.

**Independent Test**: local CRUD nested under a clinic, including cascade behavior.

**Acceptance Scenarios**:

1. **Given** a clinic, **When** two locals are added, **Then** both are listed under it.
2. **Given** a local, **When** its telephone is updated, **Then** reads under the clinic show the new value.
3. **Given** a clinic with locals, **When** the clinic is deleted, **Then** its locals no longer exist.
4. **Given** a telephone shorter than 4 or longer than 40 characters, **When** validated, **Then** it is rejected with a translated 422 error.

---

### Edge Cases

- Deleting or reading a non-existent clinic or local id returns 404, never 500.
- Duplicate clinic names are allowed (no uniqueness invented beyond the request).
- Telephone is stored verbatim after trimming; full E.164 enforcement is deferred.

## Requirements

### Functional Requirements

- **FR-001**: System MUST expose REST CRUD for clinics: create, list, read, partial update, delete.
- **FR-002**: System MUST expose REST CRUD for locals nested under a clinic.
- **FR-003**: Brand color MUST be validated as `#RRGGBB` hex and normalized to lowercase.
- **FR-004**: Telephone MUST be 4–40 characters after trimming.
- **FR-005**: Deleting a clinic MUST delete its locals.
- **FR-006**: Semantic error responses MUST be translated per the `Accept-Language` header (en/es) and carry a stable `message_id`.

### Key Entities

- **Clinic**: id, name, brand_color. Owns locals.
- **ClinicLocal**: id, clinic_id, name, telephone.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| — none — | — | Clinic and local data is corporate data, not personal data (GDPR Art. 4(1)); business telephone numbers only. |

### Processing Rules

- **Purpose & lawful basis**: no personal data processed; Art. 9 not triggered. If a sole-trader local phone ever identifies a person it remains a business contact, reviewed when staff features land.
- **Retention**: kept while the clinic is a customer; deletion is hard delete with cascade.
- **Access & audit**: non-clinical data; clinical audit rule not applicable. No personal data reaches logs.
- **Erasure / portability impact**: none — no data subject data present.
- **Cross-feature exposure**: none — no patient identifiers exist in this feature.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: Every CRUD operation of both entities completes via REST with correct status codes (201/200/204/404/422).
- **SC-002**: Semantic errors are returned in Spanish or English according to `Accept-Language`, defaulting to English.
- **SC-003**: No user-facing string is hardcoded outside the message catalogs.
- **SC-004**: A fresh environment reaches a working schema from one migration command.

## Assumptions

- "Corporative color" means the clinic's brand color, stored as `#RRGGBB`.
- Hard delete (no soft delete / no history) is acceptable for organizational data.
- Request-shape validation errors (missing fields, wrong types) return machine-readable codes without authored free text; authored strings live only in the catalogs.
- Authentication/authorization is out of scope for this feature and is a prerequisite of the first patient-data feature, not of corporate data.
