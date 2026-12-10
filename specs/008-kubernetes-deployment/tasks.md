# Tasks: Kubernetes Deployment

**Input**: plan.md + spec.md from `specs/008-kubernetes-deployment/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [x] T001 [P] Create `specs/008-kubernetes-deployment/spec.md` with the mandatory Privacy & Data Protection section
- [x] T002 [P] Create `specs/008-kubernetes-deployment/plan.md` with the constitution gate
- [x] T003 [P] Create `specs/008-kubernetes-deployment/tasks.md`
- [x] T004 [P] Verify `CARE_API_URL= npm run build` produces a bundle with no `localhost:8000` (confirmed; production build additionally uses `--no-source-maps`)

## Phase 2: Images (BLOCKS all stories)

- [x] T005 [P] [US4] Add `deploy/Dockerfile.api`: python:3.12-slim, venv, app deps including `psycopg[binary]`, non-root user, `backend/care/` + `migrations/` + `alembic.ini`, uvicorn CMD
- [x] T005a [US2] Verify `alembic upgrade head` against a real PostgreSQL 17 creates all 10 tables and the app registers a clinic against it
- [x] T006 [P] [US4] Add `deploy/Dockerfile.web`: node build stage with `CARE_API_URL= parcel build ... --no-source-maps` → nginx:1.31.9-alpine on 8080, unprivileged; copies only `index.html` + `src/`
- [x] T007 [P] [US4] Add `deploy/nginx-default.conf`: SPA `try_files` fallback, POST-only `/login` and `/refresh` proxy, `/clinics/`, `/clinic/locals`, exact `/clinic/locals`, `/openapi.json` proxy, `client_max_body_size`
- [x] T007a [P] Add root `.dockerignore` excluding `frontend/dist/`, `node_modules/`, caches and local databases from the build context
- [x] T008 [US4] Build both images locally; confirm the web image has no `localhost:8000` in any file; validate nginx config with `nginx -t`; test all 12 routes against a fake API
- [x] T008b [US4] Push `ghcr.io/edorka/care-api:v0.1` and `ghcr.io/edorka/care-web:v0.1`

**Checkpoint**: both images build, route correctly and are in the registry

## Phase 3: User Story 2 – API, PostgreSQL and migrations (P1)

**Independent test**: fresh install waits for PostgreSQL, migrates, API becomes Ready, a registered clinic survives a pod restart.

- [x] T009 [P] [US2] Add `deploy/05-postgres.yaml`: Service `postgres`, StatefulSet `postgres:17-alpine`, `care-postgres-data` PVC, `care-postgres` Secret refs, `pg_isready` probes
- [x] T010 [US2] Add `deploy/10-api.yaml`: Service `api`, Deployment `api` with `wait-for-postgres` + `migrate` init containers, `/openapi.json` probes, `care-secrets` and `care-postgres` Secret env refs, no local volume mounts

## Phase 4: User Story 1 – Public HTTPS entry point (P1) 🎯 MVP

**Independent test**: HTTPS host serves the SPA with a valid certificate; nested SPA routes and proxied API paths work.

- [x] T011 [P] [US1] Add `deploy/00-namespace.yaml` with `Namespace care`
- [x] T012 [P] [US1] Add `deploy/20-web.yaml`: Service `web` + Deployment `web`
- [x] T013 [US1] Add `deploy/30-ingress.yaml`: traefik Ingress for `care.ai.abscin.de`, `letsencrypt` ClusterIssuer annotation, TLS secret `care-web-tls`; reuse the existing cluster-scoped issuer and redirect config

## Phase 5: User Story 3 – Secrets and network isolation (P1)

**Independent test**: no secret value in Git; API and PostgreSQL unreachable from outside `care`; ghcr pulls succeed.

- [x] T014 [P] [US3] Add `deploy/40-netpol.yaml` with `web-only-from-ingress`, `api-only-from-web` and `postgres-only-from-api` policies
- [x] T015 [US3] Create `care-secrets`, `care-postgres` and copy `ghcr-pull` into namespace `care` out-of-band; verify no credential value appears in any file under `deploy/`

## Phase 6: User Story 4 – Runbook (P2)

**Independent test**: following `deploy/README.md` from scratch builds, pushes, applies and verifies the deployment.

- [x] T016 [P] [US4] Add `deploy/README.md`: kubeconfig, DNS/certificate prerequisite, Secret creation, ghcr-pull copy, build/push commands, `kubectl apply -f deploy/`, verification, rotation, `shortcut:` notes

## Final Phase: Cross-Cutting / Validation

- [x] T018 `kubectl apply --dry-run=client -f deploy/` succeeds with `KUBECONFIG=~/.kube/sommebeer`
- [x] T019 Live `kubectl apply -f deploy/` and `kubectl -n care rollout status` for the StatefulSet and both Deployments — all Ready
- [x] T020 Verify HTTPS response (200), HTTP→HTTPS redirect (308), SPA fallback on a nested route, proxied `/openapi.json` (16 paths), `POST /login` → API 422, `GET /login` → SPA
- [x] T021 Verify migration init container completed (10 tables in PostgreSQL), registration + login through the public URL, and persistence across an API pod restart
- [x] T022 `grep` check: no secret value and no `localhost:8000` in any committed `deploy/` file or production bundle
- [x] T023 Privacy pass: no patient data in manifests, labels, env values, URLs or logs; NetworkPolicies verified — probes from the `default` namespace to `api`, `postgres` and `web` all blocked
- [x] T024 Confirm no file under `backend/`, `frontend/src/`, `tests/` or `migrations/` was modified and no application dependency was added

## Known state

- Certificate `care-web-tls` remains `READY=False` because DNS for
  `care.ai.abscin.de` is not yet pointed at the node. The ACME HTTP-01 solver
  pod and challenge Ingress are present and will resolve once DNS is set.
  Documented in `deploy/README.md`.

## Dependencies & Parallelism

- T001–T004 are independent; the plan's constitution gate must pass before T005
- T005/T006/T007/T007a are parallel; T008 depends on all four; T008b depends on T008
- Phase 3 (T009/T010) and Phase 4 (T011/T012/T013) are independent once the images exist
- Phase 5 depends on the namespace from T011; T015 is an out-of-band cluster action
- Phase 6 depends on the image builds
- Final phase depends on all story phases
- Setup → Images → story phases → Final
