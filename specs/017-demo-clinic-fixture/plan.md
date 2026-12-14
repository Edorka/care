# Implementation Plan: Demo Clinic Fixture

**Branch**: `017-demo-clinic-fixture` | **Date**: 2026-12-14 | **Spec**: specs/017-demo-clinic-fixture/spec.md (draft at /home/edorka/.opencode/plan/017-demo-clinic-fixture-spec.md)  
**Summary**: Add an idempotent `infrastructure/seed/` script plus a synthetic fixture file that creates a demo clinic (local `centro`, two rooms, ten patients, a dentist and a hygienist-as-`auxiliar`, six common procedures with stock, and 40 weekday appointments) and an owner with a documented demo password. Load it into the online demo with a one-shot Kubernetes Job run via `kubectl`, not a sidecar.

## Technical Context

**Language/Version**: Python 3.14, SQLAlchemy 2.x, Alembic; kubectl against a k3s cluster.  
**Primary Dependencies**: none new. Reuse SQLAlchemy, the existing `PasswordHasher` from `application/ports.py` with its scrypt implementation, the existing SQL repositories and the `care-api:v0.9` image.  
**Storage**: existing PostgreSQL via `DATABASE_URL` from the `care-postgres` Secret; in-memory SQLite for tests.  
**Testing**: `pytest` over in-memory SQLite for idempotency, counts, specialty assignment and output hygiene.  
**Target Platform**: `care` namespace at `care.ai.abscin.de`; operator runs `kubectl apply -f deploy/demo-fixture-job.yaml`.  
**Constraints**: synthetic data only; no patient value or credential in logs/errors/URLs/responses; no changes to `domain/`, `application/`, `frontend/`, migrations or existing manifests; one-shot Job, no sidecar.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy section inventories only synthetic/fictitious data; `.example` email cannot deliver; password stored as scrypt hash and documented only in README; `DEMO-###` patient numbers identify no person; clinical rows written through repositories that already emit audit events with no patient value; logs carry no credential or patient value; deleting the clinic cascades everything |
| II. Hexagonal: no inward dependency violations | PASS | Script lives in `infrastructure/seed/` and calls inward-facing repositories and the hasher port only; `domain/` and `application/` untouched; no ORM model imported into inner layers |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | No new UI strings and no frontend change; procedure names are stored codes/names as the existing `ProcedureType` shape already does (same documented debt as spec 009); no date string concatenation — timestamps follow the existing ISO format used by `Appointment.starts_at` |
| IV. Brevity: every dependency justified | PASS | Zero new dependencies, zero ConfigMap, zero migration; one JSON data file and one script following the existing `dental_nomenclator.py` pattern; one Job manifest reusing the existing image |
| V. SDD: spec approved before this plan | PASS | spec.md drafted first; tasks derived from it; artifacts move into `specs/017-demo-clinic-fixture/` as T001 |

## Project Structure

```text
backend/care/infrastructure/seed/
  demo_fixture.py       (+demo fixture loader, idempotent)
  demo_fixture.json     (+synthetic dataset and schedule template)
  __init__.py           (unchanged)
  test_demo_fixture.py  (+pytest: idempotency, counts, specialties, output hygiene)
deploy/
  demo-fixture-job.yaml (+one-shot Job in namespace care)
  README.md             (+load command, demo credentials, cleanup, warning)
specs/017-demo-clinic-fixture/
  spec.md, plan.md, tasks.md   (moved here as T001)
```

No changes to: `domain/`, `application/`, `http/`, `frontend/`, `migrations/`, `deploy/00-40-*.yaml`, `Dockerfile.*`.

## Design Decisions

**Idempotency without a marker table.** Every fixture row gets a deterministic identity: clinic/local by `url_name=centro`, patients by `clinical_record_number=DEMO-###`, procedures by `code=DEMO-#`, workers by `name`, rooms by `code`, resources by `(gtin, lot)`, appointments by `(room, starts_at, patient)`. The script checks existing rows through the same repositories and creates only what is missing; it never renames or deletes. This is the same "lookup then create" shape as `dental_nomenclator.seed()`, so it stays consistent and needs no new migration or marker column.

**Owner creation.** Reuse `User.register(...)` from `domain/user.py` and the existing `PasswordHasher` port implementation, so the scrypt parameters and complexity rules are identical to `POST /clinics/register`. The password is read from the fixture JSON as a documented demo value, hashed on insertion and never logged. Email is `demo@care.example` (RFC 2606 reserved TLD).

**Hygienist as `auxiliar`.** `WorkerSpecialty.AUXILIAR` is the only non-dentist clinical code. Two of the six `ProcedureType` rows declare `required_specialties=["auxiliar"]`; the other four `["dentist"]`. The worker named "Higienista" uses `auxiliar`. No enum, catalog or migration change — documented as a `shortcut:` in the spec.

**Stock.** One batch per distinct `required_resource_categories` value, with synthetic GTINs (padded numeric strings unique per category), synthetic lots `DEMO-LOT-<category>`, realistic `unit` values, `max_units > 0` and `units_left == max_units`. Existing `Resource.register()` validates dates and units, so the JSON only supplies valid values.

**Schedule.** The script computes the Monday of the current ISO week on execution, then expands a 5-day × 2-room × 4-slot template into naive local `starts_at` strings using the same ISO format as `Appointment.starts_at`. Each slot is 30 minutes inside a working day, non-overlapping per room. Patient, procedure and worker are chosen deterministically by slot index; hygienist-capable slots get the hygienist. A row is created only when that `(room, starts_at, patient)` triple is absent.

**Job, not sidecar.** `deploy/demo-fixture-job.yaml` defines `kind: Job`, `metadata.name: demo-fixture`, `namespace: care`, one container from `ghcr.io/edorka/care-api:v0.9`, `env: DATABASE_URL` via `secretKeyRef: care-postgres/url`, `command: ["python", "-m", "care.infrastructure.seed.demo_fixture"]`, `restartPolicy: Never`, `backoffLimit: 0`. No change to `10-api.yaml`; no image rebuild because the API image already carries the seed module.

**Output hygiene.** The script prints only stable counts (`created=..., skipped=...`) and, on failure, a stable error id from a `SystemExit`. It never prints the password, email, patient numbers or raw DB errors. The pytest test captures stdout to assert this.

**README.** Add a "Demo fixture" section with the apply command, wait/verify command, the demo credentials, the cleanup command, and repeat the "Do not use it with real patient data" blockquote already present.

## i18n Points

No frontend, HTTP schema or message catalog changes. Procedure and worker names are stored in the existing `name` columns exactly as spec 009 stores nomenclator names; this is the already-documented debt and does not add new user-facing strings to the code. Dates use ISO strings consistent with the existing persistence format — no locale-dependent concatenation.

## Complexity Tracking

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Synthetic `DEMO-` names stored in `ProcedureType.name` (spec 009 debt) | The entity has only a `name` column; adding catalogs + API change is a separate feature | Inventing a new localized field would touch `domain/`, HTTP schemas and frontend, violating FR-009 |
| Hygienist modelled as `auxiliar` | No `HYGIENIST` enum exists; adding one touches `domain/`, i18n and a migration | A new enum is a separate feature and breaks the seed-only scope |

## Constitution Check (re-check after design)

All five principles still PASS. No dependency, no migration, no sidecar and no change to inner layers or frontend. The Job is one-shot and idempotent, so reruns cannot overwrite user edits. Spec Privacy section covers synthetic data, audit-through-repositories, erasure cascade and output hygiene. Tasks below derive directly from the spec's FRs.

## Implementation Tasks (outline; full checklist in tasks.md)

1. Move the three spec artifacts into `specs/017-demo-clinic-fixture/`.
2. Add `demo_fixture.json` with the synthetic dataset and schedule template.
3. Add `demo_fixture.py` reusing repositories, `User.register` and `PasswordHasher`.
4. Add the pytest idempotency/count/hygiene test over in-memory SQLite.
5. Add `deploy/demo-fixture-job.yaml` and document it in `deploy/README.md`.
6. Run `pytest` and `npm run build`; verify in namespace `care` with `kubectl apply` and `kubectl get job`.
