# Tasks: Dental Nomenclator Seed

**Input**: plan.md + spec.md from `specs/009-dental-nomenclator-seed/`
**Prerequisites**: constitution check in plan.md passes (violation III documented and accepted)

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [x] T001 [P] Create `specs/009-dental-nomenclator-seed/spec.md` with the mandatory Privacy & Data Protection section
- [x] T002 [P] Create `specs/009-dental-nomenclator-seed/plan.md` with the constitution gate
- [x] T003 [P] Create `specs/009-dental-nomenclator-seed/tasks.md`
- [x] T004 [P] Confirm that the nomenclator PDF is already downloaded and converted to text at `/tmp/opencode/care-catalogos/nomenclator-es.txt`

## Phase 2: Data (BLOCKS all stories)

- [x] T005 [P] [US1] Extract leaf procedures (level 5) from the PDF, reassembling split names and collapsing spaces; shorten the 8 names >120 with an ellipsis at a word boundary; validate uniqueness and non-emptiness
- [x] T006 [US1] Write `backend/care/infrastructure/seed/nomenclator.json` with the `code`/`name` pairs, `ensure_ascii=False`, sorted by code — 301 records
- [x] T007 [P] Verify the count and show a sample of the first and last records (10 blocks, 301 unique codes, max length 120)

**Checkpoint**: versioned and validated data file

## Phase 3: User Story 1 – Catalog available at a local (P1) 🎯 MVP

**Independent test**: seed on a local creates the procedures; a second run does not duplicate.

- [x] T008 [P] [US1] Create `backend/care/infrastructure/seed/__init__.py` (empty)
- [x] T009 [US1] Implement `seed(session_factory, url_name)` in `backend/care/infrastructure/seed/dental_nomenclator.py`: resolve `url_name` → `local_id`, load JSON, upsert by code via `SqlProcedureTypeRepository`, `DEFAULT_DURATION_MINUTES = 30`. Does not overwrite duration nor requirements of existing records
- [x] T010 [US1] Implement `main()` with `argparse`, `database_url_from_env()`, `build_engine`/`build_session_factory` and honest count output
- [x] T011 [US1] Add `tests/integration/test_dental_nomenclator_seed.py`: 8 tests — creation, idempotency with `id` preservation, preservation of operator adjustments, name updates, two locals, non-existent `url_name` without writes, ambiguous `url_name` without writes, exact `local_id` targeting only that local

## Phase 4: User Story 2 – Operability (P2)

**Independent test**: the command fails clearly with a non-existent local and works against SQLite and PostgreSQL.

- [x] T012 [P] [US2] Add the «Nomenclátor dental» section to `README.md`: source, date, execution command, terms of use and the `shortcut:`
- [x] T013 [US2] Run the seed against development SQLite: `created=301`, second `created=0`, non-existent `url_name` fails without writes
- [x] T014 [US2] Rebuild and publish the `care-api:v0.2` image (includes the `seed/` folder), update `deploy/10-api.yaml` and `deploy/README.md`, roll out, and run the seed against the deployment's PostgreSQL: 301 rows, 301 unique codes, `duration_minutes=30`, idempotent

## Final Phase: Cross-Cutting

- [x] T015 Run the full `pytest`: 203 passed
- [x] T016 Privacy pass: the JSON only contains codes and denominations of clinical acts; the 2 matches of "paciente" are the act type "paciente nuevo", not personal data. The script imports only `ProcedureType` and `ClinicLocalModel`, it does not query clinical tables
- [x] T017 Localization pass: no new string visible in the UI; violation III remains documented in plan.md and README.md
- [x] T018 Confirm that no file under `domain/`, `application/`, `frontend/` nor `migrations/` was modified, and that no dependency was added (the changes in `frontend/` are pre-existing from spec 007)

## Known state

- The TLS certificate for `care.ai.abscin.de` is still pending DNS configuration (spec 008, unrelated to this feature).
- The initially published `care-api:v0.1` image did not include `seed/`; `v0.2` was published and the manifest updated. With `imagePullPolicy: IfNotPresent` and a repeated tag, k3s reuses the cached image — use a new tag on each rebuild.

## Post-release fix: ambiguous `url_name`

- [x] T019 Diagnose the empty "Procedure" selector on `care.ai.abscin.de`: 4 clinics each have a local named `centro`, and `local_id_for()` used `session.scalar(...)`, which silently returned the first match. The 301 procedures were therefore in `Deploy Test Clinic`, not in the user's `Sientate` clinic.
- [x] T020 `local_id_for()` now uses `.scalars().all()` and refuses to guess when more than one local matches, reporting the count and pointing to `--local-id`; `main()` accepts an optional `--local-id UUID`, and `seed()` accepts `local_id` directly. Ambiguity produces 0 writes.
- [x] T021 Add 2 integration tests (ambiguous `url_name`, exact `local_id`); the seed test suite goes from 6 to 8 tests.
- [x] T022 Load the catalog into the `Sientate` local (`a6f10bb4-f1d1-4ed5-8780-d46cf709a5da`) via `care-api:v0.5`: `created=301 updated=0 total=301`. Verified in PostgreSQL (301 rows for that clinic) and in the browser: the "Procedure" selector shows 301 options.
- [x] T023 Document `--local-id` and the ambiguity error in `README.md`, `spec.md`, `plan.md` and `tasks.md`; publish `care-api:v0.5` and update `deploy/10-api.yaml` and `deploy/README.md`.

## Dependencies & Parallelism

- T001–T004 are independent; the plan gate must pass before T005
- T005 → T006 → T007 (sequential)
- T008 is independent of T009/T010; T011 depends on T009
- Phase 4 depends on T009/T010
- Final phase depends on all the previous ones
- Setup → Data → stories → Final
