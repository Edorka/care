# Implementation Plan: Dental Nomenclator Seed

**Branch**: `009-dental-nomenclator-seed` | **Date**: 2026-12-10 | **Spec**: `specs/009-dental-nomenclator-seed/spec.md`
**Summary**: A versioned data file with the official nomenclator's leaf procedures and an idempotent seed script that loads them into `procedure_types` of a local using the existing repository. No application code changes.

## Technical Context

**Language/Version**: Python 3.12, stdlib (`json`, `argparse`, `os`, `re`)  
**Primary Dependencies**: none new — `sqlalchemy` and `alembic` are already in the environment and in the spec 008 image; the script uses the already existing `care.infrastructure.persistence.database` and `SqlProcedureTypeRepository` (constitution IV).  
**Storage**: no new migration; it writes to the `procedure_types` table created by migration `0004_clinic_catalog`. In-memory SQLite (tests), SQLite/PostgreSQL (dev/prod) according to `DATABASE_URL`.  
**Testing**: `pytest` over in-memory SQLite with the `memory_session_factory()` fixture from `tests/conftest.py`.  
**Target Platform**: any host with `PYTHONPATH=backend` and `DATABASE_URL`; also inside the spec 008 container.  
**Constraints**: ~301 records, `code` ≤120, `name` ≤120, `duration_minutes > 0`, idempotent, no personal data.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy section: empty inventory (no personal data), non-clinical purpose, retention tied to the local with cascade deletion, no audit events because no patient data is accessed, no Art. 17/20 impact, no identifier in data/output/logs. |
| II. Hexagonal: no inward dependency violations | PASS | The script is an `infrastructure/` tool (composition-root side). Nothing is added nor modified in `domain/` nor `application/`; it uses their ports and entities as-is. Inner layers import nothing new. |
| III. i18n: no hardcoded strings, locale-aware formats | **DOCUMENTED VIOLATION** | `ProcedureType.name` already stores localized text in the current schema (spec 005). Importing the names in Spanish keeps that debt instead of fixing it. See Complexity Tracking. No new string visible in the UI is added, and the script emits no user-facing text. |
| IV. Brevity: every dependency justified | PASS | Zero new dependencies, zero endpoints, zero migrations, zero abstractions. One JSON file, one script, one test, one paragraph in the README. |
| V. SDD: spec approved before this plan | PASS | `specs/009-dental-nomenclator-seed/spec.md` written before; tasks below. |

## Project Structure

```text
backend/care/infrastructure/seed/
  nomenclator.json          versioned data: [{code, name}, ...]
  dental_nomenclator.py     seed script (argparse + existing repository)

tests/integration/
  test_dental_nomenclator_seed.py   idempotency, uniqueness, two locals, invalid url_name

README.md                  "Nomenclátor dental" section
```

`domain/`, `application/`, `frontend/`, `migrations/` and the HTTP schemas are not touched.

## Design

### Data file
- `nomenclator.json`: array of objects `{"code": "1.1.1.1.1", "name": "Exploración..."}`. JSON with `ensure_ascii=False` to preserve Spanish spelling.
- It is generated once from the PDF with an *ad hoc* parser (the parser is not versioned: it is a data preparation step, not production code — constitution IV).
- Extraction criteria: only 5-level codes (`x.x.x.x.x`), reassembling names split onto the next line and collapsing multiple spaces. Level 3/4 headers are excluded.
- Validation on generation: non-empty `code`, non-empty `name`, `len(name) <= 120`, unique codes.
- 8 names exceed 120 characters (123–152). They are shortened at the last space before character 117 and `...` is appended. The full `code` is kept, so there is no loss of identification; it is documented in the README as a user decision. `shortcut:` if the column is widened to 200 in the future, regenerate the JSON without the truncation.

### Seed script
- `argparse` with an optional positional `url_name` and an optional `--local-id UUID`; `DATABASE_URL` is read from the environment via `database_url_from_env()` (reuses the existing helper, does not duplicate logic).
- It resolves the local with a `select(ClinicLocalModel.id).where(url_name == ...)` query, using `build_engine`/`build_session_factory`. If there is no match it exits with `SystemExit` and a clear message, without writes. `url_name` is only unique within a clinic, so **more than one match also exits with an explicit ambiguity error and no writes** rather than silently seeding the first row; the operator disambiguates with `--local-id`. `seed()` accepts `local_id` directly so it stays testable without the query.
- It reads `nomenclator.json` with `Path(__file__).with_name("nomenclator.json")` (no CWD-fragile relative paths).
- Idempotency: `existing = {p.code: p for p in repo.list_for_local(local_id)}`; for each entry, if the code does not exist `ProcedureType.register(...)` + `repo.add(p)`; if it exists **and the name changed**, `p.rename(name)` + `repo.save(p)`. Neither `duration_minutes` nor the three requirement lists are touched on existing records: an operator may have adjusted them via the API and the seed must not destroy that work.
- `DEFAULT_DURATION_MINUTES = 30` as the module's single constant, applied only to new records.
- Output: one line with the `created` / `updated` / `total` counts, where `updated` counts only the names that actually changed. No procedure names nor patient data.
- The repository does a `commit` per operation; ~301 commits on the first run is acceptable for a one-off seed and avoids a long transaction. `shortcut:` if the catalog grows, group into a single transaction.

### Test
- Uses `memory_session_factory()` from `tests/conftest.py` and creates a minimal `ClinicLocalModel` directly (without going through HTTP registration).
- Cases: first run creates N; second creates 0 and keeps the `id`; two locals without collision; non-existent `url_name` writes nothing; ambiguous `url_name` writes nothing; exact `local_id` seeds only that local.
- The script is invoked as a function (`seed(session_factory, url_name, local_id)`) so it can be tested without `subprocess`; `main()` only parses arguments and builds the session factory.

## Privacy Controls Design

The catalog contains no personal data, so there are no encryption, clinical audit nor erasure controls to apply beyond the existing ones. The script:
- does not query `patients`, `users`, `audit_events`, `workers`, `rooms` nor `resources`;
- does not print procedure names (which, although not personal, minimizes output);
- writes nothing to logs;
- receives nor exposes no secrets: `DATABASE_URL` is read by the existing helper just like Alembic and the app.

## i18n Points

No user-visible text is added. The script prints a count for the operator (tool text, not UI text). The known debt is that `ProcedureType.name` persists text in Spanish: it is kept exactly as it is in the spec 005 schema, without introducing new localized strings in the presentation.

## Complexity Tracking (only if a constitution violation is taken)

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| III — `ProcedureType.name` stores localized text in Spanish | The user explicitly chose to import the names as-is, and the current schema/domain/API already define `name` as free text. Changing it now would break `ProcedureTypeCreate/Update/Out` and the spec 005 tests. | Storing only the code and resolving the name via a message catalog would require ~300 new keys in `en`/`es`, an API change and a presentation change. It remains as debt: `shortcut:` fix with catalogs when the first additional locale is added to the procedure catalog. |
| Uniform `duration_minutes = 30` | The domain requires a positive integer and the source gives no durations; the user chose a single default value. | Inventing durations per block would be equally arbitrary and more code; allowing null would force changes to the domain, ORM model, HTTP schemas and tests. `shortcut:` each clinic adjusts its durations via the API. |

## Re-check after design

I, II, IV, V remain PASS. III remains as a documented and bounded violation, explicitly accepted by the user, without expanding its surface: no new string reaches the UI and no existing catalog is modified.
