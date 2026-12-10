# Implementation Plan: Kubernetes Deployment

**Branch**: `008-kubernetes-deployment` | **Date**: 2026-12-10 | **Spec**: `specs/008-kubernetes-deployment/spec.md`
**Summary**: Flat, numbered Kubernetes manifests under `deploy/` plus two Dockerfiles and an nginx config, deploying the existing FastAPI backend and Parcel frontend to namespace `care` at `care.ai.abscin.de` on the existing k3s cluster. No application code changes.

## Technical Context

**Language/Version**: Python 3.12 (backend), Node/Parcel (frontend build), YAML manifests, Dockerfile, nginx config  
**Primary Dependencies**: none added — `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `pydantic`, `PyJWT` are already imported by the backend and come from the existing `.venv`; they are installed into the API image via a pinned requirements list. `nginx:1.31.9-alpine` is the web base (same patched version as sommebeer's frontend image). No new application dependency is introduced (constitution IV).  
**Storage**: PostgreSQL 17 StatefulSet on a `ReadWriteOnce` PVC (`local-path`), migrated by an Alembic init container. ORM models remain in `infrastructure/`; the deployment does not touch them. The constitution's production storage rule is satisfied.  
**Testing**: `kubectl apply --dry-run=client -f deploy/`, `kubectl apply -f deploy/`, `kubectl get`/`rollout status`, `curl` against the host and a `grep` check that no secret value or `localhost:8000` is baked into the production bundle.  
**Target Platform**: k3s v1.37.2 single node, Traefik ingress, cert-manager with the existing `letsencrypt` ClusterIssuer, `ghcr.io/edorka` registry.  
**Constraints**: one API replica, one PostgreSQL replica, no patient data in manifests/logs/URLs, HTTPS only, namespace `care`.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy section: full data inventory, TLS in transit, netpol isolation, audit events unchanged, erasure via existing DELETE endpoints + PVC deletion, explicit `shortcut:` notes for encryption at rest, backups and retention. No clinical value in any manifest, label, env value, URL or image layer. |
| II. Hexagonal: no inward dependency violations | PASS | No Python file is added or modified. Layer map unchanged; the deployment only packages `backend/care/` and `frontend/dist/` as-is. |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | No user-facing text is added. `Accept-Language` still flows from the browser through nginx to the API; nginx `proxy_pass` forwards all headers by default. Message catalogs are untouched. |
| IV. Brevity: every dependency justified | PASS | One new image dependency (`psycopg[binary]`, the PostgreSQL driver SQLAlchemy requires). Two Dockerfiles, one nginx config, eight small manifests, one README. Reuses the cluster's existing issuer, redirect, storage class and registry secret. Skipped Helm, backups, monitoring, quotas and HPA — none requested. |
| V. SDD: spec approved before this plan | PASS | `specs/008-kubernetes-deployment/spec.md` written first; tasks file follows this plan. |

## Project Structure

```text
deploy/
  README.md                 runbook: DNS, secrets, build/push, apply, verify, rotate
  00-namespace.yaml         Namespace care
  05-postgres.yaml          Secret-independent StatefulSet postgres + Service postgres + PVC
  10-api.yaml               Service api + Deployment api (waits for postgres, then migrates)
  20-web.yaml               Service web + Deployment web
  30-ingress.yaml           Ingress web at care.ai.abscin.de with TLS
  40-netpol.yaml            three NetworkPolicies
  Dockerfile.api            python:3.12-slim, venv, backend/ + migrations/ + alembic.ini
  Dockerfile.web            node build stage (CARE_API_URL=) → nginx:1.31.9-alpine
  nginx-default.conf        SPA fallback + same-origin API proxy
```

No files under `backend/`, `frontend/src/`, `tests/` or `migrations/` are created or modified. `frontend/dist/` is a build artifact (gitignored) and is not committed.

## Design Decisions

### API image
- `python:3.12-slim`, venv at `/opt/venv`, non-root `care` user, `/app` holds `backend/care/`, `migrations/`, `alembic.ini`.
- Installs the runtime imports of the app: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `pydantic`, `PyJWT` plus `psycopg[binary]` — the PostgreSQL driver SQLAlchemy needs for `postgresql://` URLs. Verified: `alembic upgrade head` against PostgreSQL 17 creates all 10 tables, and the app boots and registers a clinic against it.
- `CMD ["uvicorn", "care.infrastructure.http.app:app", "--host", "0.0.0.0", "--port", "8000"]` with `PYTHONPATH=/app/backend`.
- Init container runs `alembic upgrade head` with the same image, `PYTHONPATH`, `DATABASE_URL` and working directory. No separate migration image.

### Web image
- Build stage runs `npm ci` then `CARE_API_URL= parcel build index.html --dist-dir dist --no-source-maps`. Verified: with an empty `CARE_API_URL`, Parcel inlines the empty string and `api_url(path)` yields a relative path. `--no-source-maps` is required because Parcel's sourcemaps embed the original `App.jsx`, which contains the `http://localhost:8000` dev fallback; without the flag the built image leaks that string even though the compiled JS is clean. The Docker build copies only `index.html`, `src/` and the package manifests, and a root `.dockerignore` excludes prebuilt `frontend/dist/` artifacts.
- Runtime stage is `nginx:1.31.9-alpine` (patched, same as sommebeer), unprivileged `nginx` user on port 8080, `pid` moved to `/tmp`.
- `nginx-default.conf`:
  - `location / { try_files $uri /index.html; }` — SPA fallback for nested routes.
  - API proxy locations: `POST /login` and `POST /refresh` must reach the API while `GET /login` stays the SPA view. Use `limit_except POST { }` blocks with `proxy_pass http://api:80/...` and `try_files` fallback for other methods.
  - `location /clinics/` → `proxy_pass http://api:80/clinics/;` (registration endpoint).
  - `location /clinic/locals/` → `proxy_pass http://api:80/clinic/locals/;` (all catalog + locals API calls). `GET /clinic` itself is an SPA route and stays static.
  - `location = /openapi.json` and `/docs` are proxied for the readiness probe and operator verification; no patient data is involved.
  - `client_max_body_size 1m;` — registration payloads are small; prevents oversized uploads.

### Manifests
- `00-namespace.yaml`: `Namespace care`.
- `05-postgres.yaml`: `Service postgres` (5432), `StatefulSet postgres` with `postgres:17-alpine`, `replicas: 1`, `volumeClaimTemplates` for `care-postgres-data` (RWO, 2Gi, default `local-path`), `PGDATA=/var/lib/postgresql/data/pgdata`, credentials from `care-postgres` Secret via `secretKeyRef`, `pg_isready` readiness/liveness probes on 5432.
- `10-api.yaml`: `Service api` (port 80 → 8000), `Deployment api` with `replicas: 1`, `imagePullSecrets: ghcr-pull`, image `ghcr.io/edorka/care-api:v0.1`.
  - Init container `wait-for-postgres`: `pg_isready -h postgres -U care -d care` in a loop, using a small `postgres:17-alpine` image. `shortcut:` a shell retry loop instead of a dependency-ordering primitive; k3s has no built-in wait, and the migration init container would fail-fast otherwise.
  - Init container `migrate`: same API image, `alembic upgrade head`, `DATABASE_URL` from `care-postgres` Secret.
  - Explicit `CARE_ENV`, `CARE_FRONTEND_ORIGIN`, `CARE_JWT_SECRET` (`care-secrets` `secretKeyRef`), `DATABASE_URL` (`care-postgres` `secretKeyRef`). `envFrom` is not used — it would expose the whole Secret as a dumpable env block.
  - `DATABASE_URL=postgresql://care:<password>@postgres:5432/care`.
  - No volume mounts on the API pod; all state lives in PostgreSQL.
  - `readinessProbe`/`livenessProbe`: `httpGet /openapi.json` port 8000, `initialDelaySeconds: 10`.
  - `resources`: requests 128Mi/100m, limits 512Mi/500m.
- `20-web.yaml`: `Service web` (80 → 8080), `Deployment web` with `ghcr.io/edorka/care-web:v0.1`, probes on `/`, resources 32Mi/50m → 128Mi/250m.
- `30-ingress.yaml`: `ingressClassName: traefik`, `cert-manager.io/cluster-issuer: letsencrypt`, host `care.ai.abscin.de`, TLS secret `care-web-tls`. Reuses the existing cluster-scoped `letsencrypt` issuer and the existing Traefik HTTP→HTTPS `HelmChartConfig` — neither is recreated.
- `40-netpol.yaml`: three `NetworkPolicy` objects mirroring sommebeer's proven selectors — `web-only-from-ingress` (namespaceSelector `kubernetes.io/metadata.name: kube-system` + podSelector `app.kubernetes.io/name: traefik`, port 8080), `api-only-from-web` (podSelector `app: web`, port 8000), `postgres-only-from-api` (podSelector `app: api`, port 5432). A positive allow policy on a pod already denies all other ingress in k8s, so no separate default-deny is needed. `shortcut:` egress stays open (DNS + registry pulls).

### Secrets
- `care-secrets` (JWT signing key) and `care-postgres` (database user, password, database name and full URL) are created out-of-band, never committed. The URL is stored in the Secret rather than assembled in the manifest so the password never appears in a Deployment spec.
- `ghcr-pull` copied from sommebeer: `kubectl get secret ghcr-pull -n sommebeer -o yaml | sed 's/namespace: sommebeer/namespace: care/' | kubectl apply -f -`. No credential value is written into Git. The OVH terraform credentials in sommebeer's `deploy/credentials.sh` are unrelated to Kubernetes and are not copied.

### Privacy Controls Design
- Encryption in transit: Traefik terminates TLS with a cert-manager-issued certificate; the browser never talks HTTP. Internal cluster traffic (web→api) is unencrypted but never leaves the node; `shortcut:` no mTLS inside the cluster, upgrade before multi-node/real data.
- Encryption at rest: `shortcut:` not provided by `local-path`; documented in spec and README with the explicit "demo only, no real patient data" warning from the project README.
- Audit: the app's existing `SqlAuditEventRepository` writes to PostgreSQL on the PVC; the deployment does not suppress or redirect audit events.
- No patient data in logs: uvicorn access logs record method and path only; nginx uses the default combined format (no request bodies). No `--access-log` with extra fields is added. `CARE_JWT_SECRET` is injected as an env var, never echoed in a command or annotation.
- Erasure: existing `DELETE` endpoints plus PVC deletion. No backup recipe (documented `shortcut:`).
- Data mapping: unchanged; no pseudonymization or transfer of clinical data outside the `care` namespace.

## i18n Points

No user-facing text is introduced by the deployment. The `Accept-Language` header set by `App.jsx` is forwarded by nginx's default `proxy_pass` behaviour to the API, which resolves `en`/`es` catalogs as before. Message catalogs, locale selection and `Intl.DateTimeFormat` are untouched. The only text added is operator documentation in `deploy/README.md` and YAML comments, which are not user-facing strings.

## Complexity Tracking (only if a constitution violation is taken)

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two Dockerfiles | The repo has no container images at all; manifests referencing nonexistent images cannot be applied. | Building images ad-hoc outside the repo would not be reproducible and violates the operator runbook requirement. |
| In-cluster PostgreSQL StatefulSet rather than a managed database | The single-node k3s cluster has no managed PostgreSQL offering; the constitution requires PostgreSQL in production. | A managed service would need external credentials and network policy holes not available here. `shortcut:` `local-path` storage has no at-rest encryption or backups — resolve before real patient data. |

## Re-check after design

Constitution principles I–V remain PASS: no application code or user-facing strings are added; the only new image dependency is the PostgreSQL driver SQLAlchemy requires; privacy controls, erasure, audit and encryption gaps are documented with explicit `shortcut:` triggers; the spec precedes this plan and tasks.
