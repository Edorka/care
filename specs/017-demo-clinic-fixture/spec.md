# Feature Specification: Demo Clinic Fixture

**Feature Branch**: `017-demo-clinic-fixture`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: Load a synthetic demo clinic (one local, two rooms, ten patients, a dentist and a hygienist, six common procedures, stock for those procedures and four appointments per room per day) into the online demo through a Kubernetes Job executed with `kubectl`, instead of a long-running sidecar.

> **Artifact location note**: this draft is written to `/home/edorka/.opencode/plan` because the planning agent is restricted to that path. The first implementation task MUST move it to `specs/017-demo-clinic-fixture/spec.md` so the project's spec-driven convention (constitution V) is preserved.

## User Stories

### User Story 1 – The demo account is ready to sign in (Priority: P1)

An operator runs one `kubectl` command against the `care` namespace and a few seconds later the demo has a clinic, a local, an owner account, staff, catalog and stock, with a calendar full of appointments.

**Why this priority**: without a usable account and visible data the demo has no value; everything else is plumbing.

**Independent Test**: against an empty demo database, applying the Job and waiting for it to reach `Completed` lets an operator sign in at `/login` with the documented credentials and see `/clinic` with one local and populated panels.

**Acceptance Scenarios**:

1. **Given** an empty `care` database, **When** `kubectl apply -f deploy/demo-fixture-job.yaml` is run and the Job completes, **Then** exactly one demo clinic, one local with `url_name=centro`, one owner user, two active rooms, ten patients, two active workers, six procedure types and stock rows exist.
2. **Given** the Job succeeded, **When** the operator signs in at `/login` with `demo@care.example` and the documented demo password, **Then** the session is created and the browser lands on `/clinic`.
3. **Given** the owner account, **When** it is stored, **Then** its password is a scrypt hash, never plaintext, and no credential value appears in the repository, the Job logs, any API response or any URL.
4. **Given** the Job has completed, **When** the operator runs it a second time, **Then** no row is duplicated, every pre-existing `id` is unchanged and the Job still reports `Completed`.
5. **Given** the demo database already holds user-created data, **When** the Job runs, **Then** it creates only the missing fixture rows and does not rename, overwrite or delete rows it did not create.

### User Story 2 – Catalog and stock describe the six common procedures (Priority: P1)

The six most common dental procedures carry durations, required specialties and required resource categories; stock exists for every category those procedures need, so bookings and consumption can be demonstrated.

**Why this priority**: it is the clinical-looking content that makes the demo credible and exercises the resource-consumption feature.

**Independent Test**: `GET /clinic/locals/centro/procedure-types` returns six rows; at least two have `required_specialties=[auxiliar]` and the rest `[dentist]`; `GET .../resources` returns at least one batch for every category named in `required_resource_categories`.

**Acceptance Scenarios**:

1. **Given** the fixture, **When** procedure types are listed, **Then** exactly six synthetic procedures appear with positive `duration_minutes`, each using a stable synthetic code prefixed `DEMO-`.
2. **Given** the six procedures, **Then** at least two are flagged for the hygienist (`auxiliar`) and the remaining ones for the dentist (`dentist`), matching the two workers.
3. **Given** the six procedures, **When** their `required_resource_categories` are collected, **Then** the fixture contains at least one stock batch per distinct category, each with `max_units > 0` and `units_left == max_units`.
4. **Given** room capabilities, **When** a worker opens a room, **Then** both rooms are marked capable of the six procedures so any procedure can be booked in either room.
5. **Given** a hygienist-capable procedure, **When** it is booked with the hygienist worker, **Then** the API accepts it because the worker's specialty is in `required_specialties`.

### User Story 3 – The calendar is populated (Priority: P2)

Each room shows four appointments per day for five weekdays (Monday to Friday of the week in which the Job runs), giving 8 appointments a day and 40 in total, so the agenda and tables are never empty.

**Why this priority**: an empty calendar hides the appointments feature the rest of the demo builds on.

**Independent Test**: `GET /clinic/locals/centro/appointments?date=<a weekday in that week>` returns eight rows, four per room, with non-overlapping slots and valid worker/patient/procedure references.

**Acceptance Scenarios**:

1. **Given** the fixture ran on a weekday, **When** each of the five weekdays of that week is queried, **Then** eight appointments are returned per day, four for each room.
2. **Given** any two appointments in the same room and day, **When** their intervals are compared, **Then** they do not overlap and fit inside a single working day.
3. **Given** any appointment, **Then** it references one of the ten patients, one of the two workers and one of the six procedures, all scoped to the demo local.
4. **Given** a hygienist-capable procedure, **When** its appointment is created, **Then** the assigned worker is the hygienist; dentist-only procedures are assigned to the dentist.
5. **Given** the Job is rerun on a later day, **When** it regenerates appointments, **Then** earlier appointments are neither duplicated nor deleted; only genuinely missing rows are created.

### User Story 4 – The operator can run and remove the fixture (Priority: P2)

The operator has one documented command to load the fixture and one to remove the Job; no image rebuild, no sidecar and no manual SQL are needed.

**Why this priority**: a fixture nobody can run or clean up is not operable.

**Independent Test**: following `deploy/README.md` on a fresh namespace, `kubectl -n care get job demo-fixture` reaches `Completed`, and `kubectl -n care delete job demo-fixture` removes it without touching the database.

**Acceptance Scenarios**:

1. **Given** the `care` namespace and its secrets exist, **When** the documented `kubectl apply` command is run, **Then** a Job named `demo-fixture` appears and terminates with status `Completed`.
2. **Given** a failed run, **When** the Job finishes, **Then** `backoffLimit: 0` prevents a retry storm and the logs contain a stable error id plus no credential or patient value.
3. **Given** a successful load, **When** `kubectl delete job demo-fixture -n care` is run, **Then** the Job object disappears and the created clinic, rows and data remain untouched.
4. **Given** the README, **Then** it documents the command, the demo credentials, the fact the data is synthetic and the warning never to use real patient data in the demo.

## Edge Cases

- The owner's email uses the reserved `.example` TLD (RFC 2606), so it can never deliver or be mistaken for a real account; the password is a demo-only secret documented openly in the README and MUST NOT be used outside this deployment.
- `ProcedureType.required_specialties` uses the existing `WorkerSpecialty.AUXILIAR` code; the hygienist is modelled as `auxiliar`, so no enum, migration, i18n catalog or domain change is needed.
- Patient rows carry only `clinical_record_number` (`DEMO-001`…`DEMO-010`); the schema has no name, birth date or contact field, so no person is identified.
- Appointment times are naive local timestamps derived from the execution date; no timezone conversion, DST calculation or locale string concatenation is introduced.
- A rerun on a different day creates a new week of appointments but leaves older ones intact; idempotency is keyed by a deterministic synthetic identity, not by "wipe and reload".
- The Job is a one-shot with `restartPolicy: Never` and `backoffLimit: 0`; no long-running sidecar, no CronJob and no change to `10-api.yaml` is added.
- The Job reuses `ghcr.io/edorka/care-api:v0.9`, which already contains the seed script, SQLAlchemy repositories and the scrypt hasher; no new image, dependency or ConfigMap is required.
- All clinical reads/writes go through the existing repositories, which already emit `AuditEvent` rows with the acting user's id and no patient value; the Job itself emits no raw log line containing a patient number, email or password.
- `shortcut:` the fixture is a one-shot operator tool; there is no automatic refresh, no schedule and no cleanup of appointments beyond deleting the clinic. Upgrade to a managed fixture pipeline if the demo needs to reseed itself.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add a versioned synthetic fixture data file under `backend/care/infrastructure/seed/` describing the clinic, local, rooms, patients, workers, six procedures, their requirements, stock and appointment schedule template.
- **FR-002**: System MUST add an idempotent seed script under `backend/care/infrastructure/seed/` that reads `DATABASE_URL` from the environment and uses the existing SQL repositories and `PasswordHasher` to create missing rows only, without renaming or deleting existing ones.
- **FR-003**: The fixture MUST create one clinic, one local with `url_name=centro`, two active rooms, ten patients (`DEMO-001`…`DEMO-010`), two active workers (one `dentist`, one `auxiliar` representing the hygienist) and one owner user with email `demo@care.example` and a scrypt-hashed demo password satisfying the registration complexity rules.
- **FR-004**: The fixture MUST create exactly six synthetic `ProcedureType` rows with positive durations and `DEMO-` prefixed codes; at least two MUST declare `auxiliar` in `required_specialties` and the rest `dentist`.
- **FR-005**: The fixture MUST create `RoomCapability` rows linking both rooms to all six procedures and at least one `Resource` batch per distinct `required_resource_categories` value, each with `max_units > 0` and `units_left == max_units`.
- **FR-006**: The fixture MUST create four non-overlapping appointments per room per weekday (Monday to Friday of the week of execution), assigning hygienist-capable procedures to the hygienist and the rest to the dentist.
- **FR-007**: System MUST add `deploy/demo-fixture-job.yaml` defining a one-shot Job named `demo-fixture` in namespace `care`, using the existing `care-api` image, injecting `DATABASE_URL` from the `care-postgres` Secret, with `restartPolicy: Never` and `backoffLimit: 0`, runnable via `kubectl apply -f deploy/demo-fixture-job.yaml`.
- **FR-008**: System MUST document in `deploy/README.md` the apply command, the demo credentials, the synthetic nature of the data, the cleanup command and the "do not use real patient data" warning.
- **FR-009**: System MUST NOT add dependencies, HTTP endpoints, Alembic migrations, ConfigMaps, sidecars or changes to `domain/`, `application/`, `frontend/` or existing Kubernetes manifests.
- **FR-010**: System MUST NOT print the demo password, email, patient numbers or any credential/patient value in Job logs, errors or API responses; failures MUST use stable error ids.
- **FR-011**: System MUST add a pytest test over in-memory SQLite asserting idempotency, the expected row counts, hygienist/dentist assignment and that no patient value or password appears in captured output.
- **FR-012**: Every clinical read/write performed by the script MUST go through the existing repositories so audit events keep being emitted with the actor id and no patient value.

### Key Entities

- **Demo fixture**: synthetic, versioned dataset with no personal data, keyed by stable `DEMO-` codes so reruns do not duplicate rows.
- **Demo owner account**: fictitious `.example` email and scrypt hash, created once.
- **Demo schedule**: deterministic weekday template expanded at execution time into appointments for both rooms.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| Clinic name, local name, `url_name`, telephone | non-personal premises data | Identify the demo premises; outside GDPR material scope. |
| Owner name, `.example` email, scrypt hash | fictitious ID / credential | Provide a sign-in account; no real person or deliverable address. Art. 6(1)(b) does not apply to a synthetic account. |
| Worker names and `auxiliar`/`dentist` codes | fictitious staff data | Show schedulable personnel; no real employee. |
| Patient numbers `DEMO-001`…`DEMO-010` | synthetic identifiers | Populate the agenda; no natural person, diagnosis, note or contact. |
| Procedure codes/names, stock, appointments | non-personal operational data | Demonstrate catalog, stock and scheduling; no health data of a person. |

Every row in this fixture is synthetic. No real patient, staff member or owner is represented, so Art. 9 is not triggered and the constitution's ban on using clinical data in demos is respected.

### Processing Rules

- **Purpose & lawful basis**: not applicable — the dataset is synthetic and no GDPR basis is needed; the demo deployment is explicitly not for real patient data (see `deploy/README.md`).
- **Retention**: the Job object is removed with `kubectl delete job` after use; the rows live only in the demo database and disappear when the demo clinic is deleted (cascade). No synthetic patient number is retained in logs.
- **Access & audit**: clinical rows are written through repositories that already emit `AuditEvent` with the token's `sub` as actor and no patient value. The Job is an operator tool: it emits no clinical audit event for the synthetic setup itself and never logs a patient number, email or password.
- **Erasure / portability impact**: none — no real person is affected. Deleting the demo clinic cascades to locals, workers, patients, procedures, stock and appointments.
- **Cross-feature exposure**: the `.example` address cannot receive mail; the password exists only as a scrypt hash in the database and as a documented demo string in the README. No credential or patient value appears in a URL, log, error, analytics payload or response.
- **Encryption**: unchanged — HTTPS in transit via the existing Traefik certificate; no field-level encryption is needed for synthetic data, and the deployment's encryption-at-rest shortcut stays documented as a blocker for real health data.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: Applying the Job on an empty demo database produces the exact documented counts: 1 clinic, 1 local, 2 rooms, 10 patients, 2 workers, 1 owner, 6 procedures, stock for every required category and 40 appointments (4 per room × 2 rooms × 5 weekdays).
- **SC-002**: Signing in with the documented `.example` credentials succeeds and lands on `/clinic`; the password is stored only as a scrypt hash.
- **SC-003**: At least two procedures accept the `auxiliar` hygienist and the rest require the dentist; both rooms are capable of all six procedures.
- **SC-004**: Rerunning the Job creates no duplicates and preserves all pre-existing `id`s; appointments from an earlier run are not deleted.
- **SC-005**: `kubectl -n care get job demo-fixture` reaches `Completed` and `kubectl -n care delete job demo-fixture` removes only the Job.
- **SC-006**: The pytest suite passes, including the idempotency/count test; `npm run build` remains green; no new dependency or migration is added.
- **SC-007**: No patient number, email or password appears in Job logs, errors, API responses, the data file beyond its documented demo values, or test output.
- **SC-008**: No file under `domain/`, `application/`, `frontend/`, `migrations/` or existing `deploy/*.yaml` is modified.

## Assumptions

- The `care` namespace, `care-postgres` Secret and `care-api` image already exist per `deploy/README.md`; the Job only needs `DATABASE_URL` from that Secret.
- "Four appointments per day per room" means the five weekdays (Monday–Friday) of the week in which the Job runs; weekends are left empty.
- The hygienist is represented by `WorkerSpecialty.AUXILIAR` because no `HYGIENIST` enum exists; adding one would touch `domain/`, i18n and a migration and is explicitly out of scope.
- The six procedures are synthetic demo entries named after common dental acts; they are not imported from the official nomenclator and are prefixed `DEMO-` to stay distinguishable.
- Appointment timestamps are naive local times with no timezone field, consistent with the existing `Appointment.starts_at` string column and the spec 011 decisions.
- The demo password is intentionally weak-but-valid and publicly documented; it is valid only for this demo account and MUST NOT be reused.
- The fixture script is run with `PYTHONPATH=backend` from the repo root, like the existing nomenclator seed.
- Specs are drafted in `/home/edorka/.opencode/plan/` during Plan mode and copied to `specs/017-demo-clinic-fixture/` at implementation time.
