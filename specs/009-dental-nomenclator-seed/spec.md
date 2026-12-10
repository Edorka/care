# Feature Specification: Dental Nomenclator Seed

**Feature Branch**: `009-dental-nomenclator-seed`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: Import the procedure catalog of the Nomenclátor of the Consejo General de Colegios de Odontólogos y Estomatólogos de España as `ProcedureType`, via an idempotent seed script.

## User Stories

### User Story 1 – The procedure catalog is available at a local (Priority: P1)

An operator runs a command and the official nomenclator procedures are registered at a specific local, ready to be queried through the existing API.

**Why this priority**: without imported data there is no value; everything else is infrastructure.

**Independent Test**: with an empty database and an existing local, running the seed creates the procedures; `GET /clinic/locals/{url_name}/procedure-types` returns them sorted by code.

**Acceptance Scenarios**:

1. **Given** an existing local, **When** the seed is run, **Then** the nomenclator's leaf procedures are created with their hierarchical code and their name in Spanish.
2. **Given** the seed has run, **When** the procedures endpoint is queried, **Then** each row has a `code` unique within the local and a positive `duration_minutes`.
3. **Given** the seed has run twice, **When** it is run again, **Then** no procedure is duplicated and the result is identical.
4. **Given** a procedure already exists with the same code, **When** the seed is run, **Then** its name is updated if it differs, without changing its `id` nor overwriting the duration or requirements an operator may have adjusted via the API.
5. **Given** two different locals, **When** the seed is run in each one, **Then** each local has its own copy of the procedures and there is no code collision.

### User Story 2 – The operator controls the target and can verify the result (Priority: P2)

The script receives the target local and the data source, and reports how many records it created or updated.

**Why this priority**: a seed that cannot be directed or verified is not operable.

**Independent Test**: running the seed with a non-existent `url_name` fails with a clear error; with a valid one it prints the count.

**Acceptance Scenarios**:

1. **Given** a `url_name` that does not exist, **When** the seed is run, **Then** it terminates with a clear error and creates no procedure.
2. **Given** several locals sharing a `url_name`, **When** the seed is run with that `url_name`, **Then** it reports the ambiguity and creates nothing; **When** run with `--local-id`, **Then** it seeds exactly that local.
3. **Given** a successful seed, **When** it finishes, **Then** it shows the number of procedures created and updated, without printing procedure names or patient data.
4. **Given** `DATABASE_URL` pointing to PostgreSQL, **When** the seed is run, **Then** it works the same as against SQLite.

## Edge Cases

- The nomenclator PDF has names split across several lines (`... Realización y` + `evaluación`); parsing must reassemble them.
- Some codes are section headers (levels 3 and 4, in uppercase) and not procedures; only level-5 leaves are imported.
- There are names with multiple spaces due to the PDF's column layout; they are normalized to a single space.
- `ProcedureType.name` has a 120-character limit; 8 nomenclator procedures exceed it (123–152). They are shortened at the last space before character 117 and `...` is appended. The full `code` is kept to identify them unambiguously.
- `procedure_types` has `UniqueConstraint("local_id", "code")`; the seed must respect it and be idempotent.
- The nomenclator **does not provide durations**; `ensure_duration` requires a positive integer.
- The nomenclator **does not provide** specialties, resource categories or equipment; those fields remain empty, which is their default value in the domain.
- The script runs outside the HTTP process, so it emits no clinical audit events: it does not access patient data, it only writes to `procedure_types`.
- `shortcut:` the data file is generated once from the 2004 PDF (first provisional version); there is no automatic update mechanism for the nomenclator.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add a versioned data file with the nomenclator's leaf procedures, containing `code` and `name` in Spanish. Names exceeding 120 characters MUST be shortened at the nearest word boundary with the `...` suffix, keeping the `code` intact.
- **FR-002**: System MUST add a seed script that reads that file and uses `SqlProcedureTypeRepository` to create/update the `ProcedureType` of a local.
- **FR-003**: System MUST accept either the `url_name` of the target local or an exact `--local-id` UUID, and resolve it to `local_id` before writing. A non-existent `url_name` MUST fail without creating anything. When several locals share the same `url_name`, the seed MUST refuse to guess, report the ambiguity and create nothing; the operator resolves it with `--local-id`.
- **FR-004**: System MUST use `DATABASE_URL` from the environment, just like the application and Alembic.
- **FR-005**: System MUST assign a single constant `DEFAULT_DURATION_MINUTES = 30` to all procedures, because the nomenclator gives no durations. `shortcut:` uniform non-clinical value; each clinic adjusts its durations via the API.
- **FR-006**: System MUST leave `required_specialties`, `required_resource_categories` and `required_equipment` empty, because the source does not provide them.
- **FR-007**: System MUST be idempotent: running it twice on the same local creates no duplicates nor changes existing `id`.
- **FR-008**: System MUST report created and updated counts; MUST NOT print patient data, procedure names nor secret values.
- **FR-009**: System MUST NOT add dependencies, HTTP endpoints, routes, Alembic migrations nor changes in `domain/`, `application/` or `frontend/`.
- **FR-010**: System MUST NOT modify the HTTP schema nor the `ProcedureType` types.
- **FR-011**: System MUST document the source, its date, the license/terms of use and the execution procedure in `README.md`.
- **FR-012**: System MUST include a test that checks idempotency and code uniqueness over in-memory SQLite.

### Key Entities

- **Nomenclator procedure**: hierarchical code (`1.1.1.1.1` … `10.4.1.1.1`) and clinical denomination in Spanish. Contains no personal data.
- **ProcedureType**: existing domain entity; target of the import.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| None | — | The catalog contains exclusively denominations of clinical acts and their codes. There are no patients, contacts, diagnoses nor health data of persons. |

No personal data is processed. The script does not read the `patients`, `users`, `audit_events` nor `workers` tables.

### Processing Rules

- **Purpose & lawful basis**: not applicable (Art. 9 is not triggered). It is an operational reference catalog, not a processing of persons' health data.
- **Retention**: procedures persist as long as the local exists; they are deleted in cascade with it (`ondelete=CASCADE`). There is no retention of personal data.
- **Access & audit**: the script is an operator tool that writes only to `procedure_types`. It emits no clinical audit events because it does not access patients' clinical data. Subsequent reads via the API follow the existing authentication regime.
- **Erasure / portability impact**: no impact. Deleting the local deletes its copy of the catalog; there are no patient data to propagate.
- **Cross-feature exposure**: no patient identifier, medical record number nor UUID appears in the data file, in the script output, in logs nor in errors. The local's `url_name` is a slug of a business name, not a personal identifier.
- **Encryption**: not applicable to these data. The PostgreSQL connection uses the same `DATABASE_URL` as the application, encrypted in transit according to the spec 008 deployment.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: The data file contains the ~301 leaf procedures of the nomenclator, each with non-empty `code` and non-empty `name` of ≤120 characters; the 8 long names end in `...` and keep their code.
- **SC-002**: Running the seed on a local creates exactly that number of `ProcedureType`, all with `duration_minutes = 30` and the three requirement lists empty.
- **SC-003**: A second run creates 0 records, updates existing ones without changing their `id`, and the total remains the same.
- **SC-004**: Running the seed in two different locals produces two independent copies without code collision.
- **SC-005**: A non-existent `url_name` produces a clear error and 0 writes; an ambiguous `url_name` also produces a clear error and 0 writes, while `--local-id` seeds exactly that local.
- **SC-006**: The idempotency test passes over in-memory SQLite; the full `pytest` suite stays green.
- **SC-007**: No patient data appears in the data file, in the script output nor in the tests.
- **SC-008**: No file under `domain/`, `application/`, `frontend/` nor `migrations/` is modified; no dependencies are added.

## Assumptions

- The **first** catalog among those identified is used: «CÓDIGO DE TRATAMIENTOS, ACTOS DENTALES Y NOMENCLÁTOR», Ilustre Consejo General de Colegios de Odontólogos y Estomatólogos de España, first provisional version, October 2004, obtained from `https://gacetadental.com/wp-content/uploads/2025/10/Anexo-III-Nomenclator-para-odontologia.pdf`.
- User decision: single default duration, names in Spanish as-is, procedures only (no materials), and idempotent seed script as the entry mechanism.
- The Spanish name is stored in `ProcedureType.name` following the already existing schema. `shortcut:` this contradicts constitution principle III (the model should not store localized text); it is documented as known debt in the plan. Fixing it would require message catalogs with ~300 keys and an API change, outside the requested scope.
- The catalog is versioned as a data file generated once; the original PDF is not added to the repository (size, binary and unverified redistribution terms).
- The script is run with `PYTHONPATH=backend` from the repo root, just like the README commands.
- The target local already exists (created by clinic registration); the script creates neither clinics nor locals.
- The nomenclator codes are used literally as `code`, without a version prefix; a future nomenclator revision might require a prefix to avoid collisions.
