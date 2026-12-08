# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`  
**Created**: [DATE]  
**Status**: Draft  
**Input**: [user request summary]

## User Stories

### User Story 1 – [Title] (Priority: P1)

[One sentence description]

**Why this priority**: [reason]

**Independent Test**: [how this story alone delivers verifiable value]

**Acceptance Scenarios**:

1. **Given** [state], **When** [action], **Then** [outcome]

---

### User Story 2 – [Title] (Priority: P2)

[repeat as needed; each story independently testable]

---

### Edge Cases

- [what happens when boundaries are hit]

## Requirements

### Functional Requirements

- **FR-001**: System MUST [capability]
- **FR-002**: System MUST [capability]

### Key Entities

- **[Entity]**: [what it represents, key attributes, relationships — no tech details]

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| [field] | [category] | [explicit justification] |

### Processing Rules

- **Purpose & lawful basis**: [e.g. Art. 9(2)(h) — provision of health care]
- **Retention**: [how long, what happens after]
- **Access & audit**: [which roles, what audit events are emitted]
- **Erasure / portability impact**: [how this feature reacts to Art. 17 / 20 requests]
- **Cross-feature exposure**: [confirm: no patient data in logs, errors, URLs, analytics]

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: [measurable outcome, e.g. "Patients book an appointment in under 2 minutes"]
- **SC-002**: [privacy-related outcome, e.g. "No patient identifier appears in any log output"]

## Assumptions

- [defaults taken where the request was silent]
