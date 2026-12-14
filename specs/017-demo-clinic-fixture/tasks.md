# Tasks: Demo Clinic Fixture

**Branch**: `017-demo-clinic-fixture` | **Spec**: spec.md | **Plan**: plan.md

## Setup

- [x] T001 Move the spec, plan and tasks artifacts into `specs/017-demo-clinic-fixture/`.

## Implementation

- [x] T002 Add `backend/care/infrastructure/seed/demo_fixture.json` with the synthetic dataset: clinic, local `centro`, two rooms, ten patients, two workers, six procedures with requirements, stock batches and the weekday schedule template.
- [x] T003 Add `backend/care/infrastructure/seed/demo_fixture.py`: idempotent loader using `SqlClinicRegistrationRepository`, `SqlUserLookup`, `ScryptPasswordHasher`, the local-scoped SQL repositories and `SqlAppointmentRepository`. No renaming or deleting; prints only stable counts; `DATABASE_URL` from env.
- [x] T004 Add `tests/integration/test_demo_fixture_seed.py` over in-memory SQLite: idempotency, exact counts, hygienist/dentist assignment, six procedures, stock coverage, 40 appointments and output hygiene (no password, email or patient number in captured stdout).
- [x] T005 Add `deploy/demo-fixture-job.yaml`: one-shot Job `demo-fixture` in namespace `care`, existing `care-api` image, `DATABASE_URL` from `care-postgres`, `restartPolicy: Never`, `backoffLimit: 0`.
- [x] T006 Update `deploy/README.md` with the apply/verify/cleanup commands, demo credentials, synthetic-data notice and the real-patient-data warning.

## Verification

- [x] T007 Run `pytest` and `npm run build`; all green (262 passed; build succeeded).
- [x] T008 Verify the Job manifest: `KUBECONFIG=~/.kube/sommebeer kubectl apply --dry-run=client -f deploy/demo-fixture-job.yaml` succeeds (`job.batch/demo-fixture created (dry run)`). The plain shell had no `KUBECONFIG` set; exporting the kubeconfig from `deploy/README.md` resolves it.
- [x] T010 Load the fixture into the live demo via `kubectl port-forward statefulset/postgres 15432:5432 -n care` and the seed script with `DATABASE_URL` from the `care-postgres` Secret. Result: `created=79 skipped=0`; a second run gives `created=0 skipped=79`. Verified in DB: demo clinic has 2 rooms, 10 patients, 2 workers, 6 procedures, 4 resources and 40 appointments; the four pre-existing clinics are untouched. Port-forward closed afterwards.

## Constitution Check

- [x] T009 Re-check all five principles after implementation (recorded in plan.md).
