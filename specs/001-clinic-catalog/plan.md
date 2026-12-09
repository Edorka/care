# Implementation Plan: Clinic Catalog

**Branch**: `001-clinic-catalog` | **Date**: 2026-12-09 | **Spec**: specs/001-clinic-catalog/spec.md
**Summary**: Clinic and ClinicLocal entities with REST CRUD, hexagonal layering, translated semantic errors.

## Technical Context

**Language/Version**: Python 3.14  
**Primary Dependencies**: FastAPI (validation + OpenAPI at zero cost), SQLAlchemy 2 + Alembic (project persistence baseline), pytest + httpx (tests)  
**Storage**: SQLAlchemy + Alembic migrations — SQLite in-memory (tests), SQLite file (development), PostgreSQL (production). ORM models live only in `infrastructure/` (constitution II).  
**Testing**: pytest  
**Target Platform**: Linux server  
**Constraints**: ids stored as string uuids for a single code path across SQLite/PostgreSQL; tests build schema via metadata (`Base.metadata.create_all`) for speed while migrations are verified separately against a real file, upgrade and downgrade.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | spec Privacy section: no personal data, rules state not-applicable explicitly |
| II. Hexagonal: no inward dependency violations | PASS | layer map below; domain imports only stdlib; contract test guards adapter |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | `infrastructure/http/i18n.py` catalogs en/es, `Accept-Language` resolution; request-shape validation returns codes only (spec assumption) |
| IV. Brevity: every dependency justified | PASS | list above; no settings lib (stdlib env), no UUID type per dialect |
| V. SDD: spec approved before this plan | PASS | spec.md approved 2026-12-09 |

## Project Structure

```text
backend/care/
  domain/          clinic.py (entities, validation, errors), clinic_repository.py (ports)
  application/     clinic_use_cases.py (functions taking ports + primitives)
  infrastructure/
    persistence/   models.py, clinic_repository_sql.py, database.py
    http/          app.py (routes, wiring, error handlers), schemas.py, i18n.py
migrations/        alembic env + 0001_clinic_catalog

tests/
  unit/            test_clinic.py, test_clinic_use_cases.py (in-memory fake repos)
  contract/        test_clinic_repository_contract.py (SQLAlchemy adapter, sqlite memory)
  integration/     test_clinic_api.py (TestClient, en/es errors, cascade)
```

## Privacy Controls Design

No personal data in scope. Assurance is negative: schemas contain no personal fields, error payloads contain no request data, logs emit ids only. Reviewed again at the first patient-data feature.

## i18n Points

- Semantic domain errors (not found, invalid color, invalid telephone) resolve through `i18n.py` catalogs keyed by message id, locale from `Accept-Language` (primary tag, fallback `en`).
- Responses include `message_id` so future clients can re-translate.
- Pydantic request-shape errors are returned without their English `msg`/`input` fields (loc + type only) — known limit: no authored translations for structural errors until a UI needs them.

## Complexity Tracking

None.
