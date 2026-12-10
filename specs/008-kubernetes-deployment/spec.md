# Feature Specification: Kubernetes Deployment

**Feature Branch**: `008-kubernetes-deployment`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: Create a `deploy/` folder with Kubernetes recipes to deploy Care, using the sibling `sommebeer` project for credentials/naming conventions; namespace `care`, domain `care.ai.abscin.de`, recipes validated with `kubectl`.

## User Stories

### User Story 1 – Care is reachable at its domain over HTTPS (Priority: P1)

A visitor opens `https://care.ai.abscin.de` and reaches the demo frontend; the browser talks to the API same-origin with no CORS configuration.

**Why this priority**: without a public TLS entry point the deployment delivers nothing.

**Independent Test**: `kubectl apply -f deploy/` followed by an HTTPS request to the host returns the frontend HTML, a certificate issued by the existing `letsencrypt` ClusterIssuer, and HTTP redirects to HTTPS.

**Acceptance Scenarios**:

1. **Given** the cluster with traefik, cert-manager and the `letsencrypt` ClusterIssuer, **When** `kubectl apply -f deploy/` is run, **Then** namespace `care` and all Care resources are created.
2. **Given** DNS for `care.ai.abscin.de`, **When** the host is opened over HTTPS, **Then** a valid certificate for that host is served and the Ingress routes to the `web` Service.
3. **Given** an HTTP request to the host, **When** it arrives at Traefik, **Then** the existing node-level redirect sends it to HTTPS; ACME HTTP-01 still succeeds.
4. **Given** an unknown SPA path such as `/clinic/centro/workers`, **When** requested directly, **Then** nginx serves `index.html` so the client-side router resolves it.

### User Story 2 – API, database and migrations run together (Priority: P1)

The API starts only after Alembic has migrated the schema, and clinical data survives a pod restart.

**Why this priority**: the API fails against an old schema and the demo data must not vanish on every rollout.

**Independent Test**: on a fresh install the migration init container completes, the API pod becomes Ready, `POST /clinics/register` succeeds, a pod deletion preserves the record, and `GET /clinic` with the issued token returns it.

**Acceptance Scenarios**:

1. **Given** an empty database volume, **When** the API pod starts, **Then** the `alembic upgrade head` init container runs to completion before uvicorn starts.
2. **Given** a successful migration, **When** the readiness probe hits `/openapi.json` on port 8000, **Then** the API pod becomes Ready.
3. **Given** a registered clinic, **When** the API pod is deleted and recreated, **Then** the clinic is still readable because PostgreSQL persists it on its own PVC.
4. **Given** `CARE_ENV=production`, **When** the app boots, **Then** `CARE_FRONTEND_ORIGIN` is the explicit `https://care.ai.abscin.de` origin and the app does not fall back to a wildcard or local origin.
5. **Given** a missing `CARE_JWT_SECRET`, **When** the app boots, **Then** startup fails loudly rather than issuing unsigned tokens.

### User Story 3 – Secrets and network isolation (Priority: P1)

Signing keys and database credentials live in a Secret, and only the intended pods can reach each other.

**Why this priority**: GDPR Art. 9 health data and the existing cluster conventions demand it.

**Independent Test**: no secret value appears in any manifest in Git; the API pod reads `CARE_JWT_SECRET` from a Secret; NetworkPolicies allow only ingress→web, web→api, and deny direct access to the API from other namespaces.

**Acceptance Scenarios**:

1. **Given** the repo, **When** manifests are inspected, **Then** no JWT secret, password or token value is present; only `secretKeyRef` references and a documented `kubectl create secret` command exist.
2. **Given** the `care-secrets` Secret, **When** the API Deployment is applied, **Then** `CARE_JWT_SECRET` and `DATABASE_URL` are injected via `secretKeyRef`.
3. **Given** NetworkPolicies, **When** a pod outside the `care` namespace tries the `api` Service, **Then** the connection is refused; `web` reaches `api` and Traefik reaches `web`.
4. **Given** the `ghcr-pull` image pull Secret, **When** images are pulled from `ghcr.io/edorka/`, **Then** authentication succeeds.

### User Story 4 – Reproducible images and an operator runbook (Priority: P2)

An operator can rebuild both images, publish them and roll out an update with one documented sequence.

**Why this priority**: manifests referencing images that cannot be rebuilt are not a deployment.

**Independent Test**: the documented build commands produce `care-api` and `care-web` images, push them to `ghcr.io/edorka`, and `kubectl apply -f deploy/` + `kubectl rollout restart` picks up the new tag.

**Acceptance Scenarios**:

1. **Given** the repo root, **When** the documented `docker build` commands run, **Then** both images build with no interactive steps.
2. **Given** the frontend build, **When** `CARE_API_URL` is unset, **Then** the bundle uses same-origin relative API paths through the nginx proxy (no `localhost:8000` in the production bundle).
3. **Given** `deploy/README.md`, **When** followed from scratch, **Then** DNS, secret creation, apply order, verification and secret rotation are all covered.

## Edge Cases

- The backend has no `/health` route; readiness/liveness must probe FastAPI's `/openapi.json` instead.
- `CARE_API_URL` is inlined by Parcel at build time. An absolute origin would reintroduce CORS; the production image must build without `CARE_API_URL` set to an absolute URL and nginx must proxy the API paths same-origin.
- SPA nested routes need `try_files $uri /index.html`; a plain static `dist/` serve returns 404 on direct hits (documented in the current README).
- The API's `CARE_FRONTEND_ORIGIN` validation rejects `http`, `localhost` and empty values in production, so the manifest must supply an explicit `https` origin.
- PostgreSQL runs as a single-replica StatefulSet on a `ReadWriteOnce` PVC; the API waits for it in an init container before migrating.
- The existing `letsencrypt` ClusterIssuer and Traefik HTTP→HTTPS HelmChartConfig are cluster-scoped from the sommebeer deployment; Care must reuse, not redefine or overwrite them.
- `ghcr-pull` is namespace-scoped; it must exist in `care` before the first pull.
- Alembic migrations use `DATABASE_URL` from the environment; the init container must see the same Secret value as the API container.
- No patient data is seeded, logged or placed in URLs by these recipes; the demo notice remains in the UI.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add a `deploy/` folder at the repo root containing numbered Kubernetes manifests and a `README.md`.
- **FR-002**: System MUST create namespace `care` and put every Care resource in it.
- **FR-003**: System MUST expose `care.ai.abscin.de` through a traefik Ingress with TLS terminated by a cert-manager `letsencrypt` ClusterIssuer, reusing the cluster's existing issuer.
- **FR-004**: System MUST deploy PostgreSQL as a single-replica StatefulSet with a PVC-backed data directory, and the FastAPI backend as a Deployment whose init container waits for PostgreSQL and runs `alembic upgrade head` using the same image. The API image MUST include a PostgreSQL driver.
- **FR-005**: System MUST deploy the Parcel frontend as an nginx Deployment serving the built bundle with SPA fallback and reverse-proxying the API paths to the `api` Service same-origin.
- **FR-006**: System MUST inject `CARE_ENV`, `CARE_FRONTEND_ORIGIN`, `CARE_JWT_SECRET` and `DATABASE_URL` into the API containers; secrets MUST come from `care-secrets` (JWT) and `care-postgres` (database URL) Secrets and MUST NOT be committed.
- **FR-007**: System MUST add a Dockerfile for the API and a Dockerfile plus nginx config for the web image, with documented build/push commands targeting `ghcr.io/edorka/`.
- **FR-008**: System MUST add NetworkPolicies restricting ingress to: Traefik (`kube-system`) → `web`, `web` → `api`, `api` → `postgres`, and denying all other ingress to `api` and `postgres`.
- **FR-009**: System MUST reference the `ghcr-pull` image pull Secret and document how to create it in the `care` namespace.
- **FR-010**: System MUST use `/openapi.json` for API readiness and liveness probes because no `/health` endpoint exists.
- **FR-011**: System MUST keep the frontend bundle and its sourcemaps free of an absolute API origin in production; `CARE_API_URL` MUST NOT be set to `http://localhost:8000` or any cross-origin URL in the image build. Production builds MUST use `--no-source-maps` so the original source (which contains the dev fallback) is not shipped.
- **FR-012**: System MUST NOT add application code, dependencies, backend routes, message catalogs or migrations.
- **FR-013**: System MUST document DNS, secret creation, apply order, verification, image rebuild/push and secret rotation in `deploy/README.md`.
- **FR-014**: System MUST validate the recipes with `kubectl apply --dry-run=client` and a live `kubectl apply` against the cluster using `KUBECONFIG=~/.kube/sommebeer`.

### Key Entities

- **Namespace `care`**: isolation boundary for all Care resources.
- **Ingress `web`**: the single public entry point at `care.ai.abscin.de`.
- **Deployment `api`**: the FastAPI process plus migration init container.
- **Deployment `web`**: nginx serving the SPA and proxying API calls.
- **Service `api` / `web`**: ClusterIP frontends for the pods.
- **Secret `care-secrets`**: JWT signing key and database URL.
- **Secret `ghcr-pull`**: registry credentials copied from the sibling project's namespace.
- **StatefulSet `postgres`**: PostgreSQL 17 with a `care-postgres-data` PVC, `postgres` Service and credentials from `care-postgres` Secret.
- **PersistentVolumeClaim `care-postgres-data`**: the PostgreSQL data directory.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| Owner email, name, surname, password hash | contact / credential | Clinic registration demo (`POST /clinics/register`); Art. 6(1)(b) account creation. Already in specs 002/004. |
| `clinical_record_number`, patient, worker, room, resource rows | health-adjacent / staff contact | Existing clinical catalog endpoints (spec 005); reachable through the deployed API. |
| `CARE_JWT_SECRET` | credential (not personal data) | Signs access/refresh tokens; compromise would expose all of the above. |
| PostgreSQL data directory | container for all of the above | Stores whatever the demo user submits. |

No patient data is created by the deployment itself. No clinical value is placed in a manifest, label, annotation, environment value, log line, URL or image layer.

### Processing Rules

- **Purpose & lawful basis**: unchanged from features 002/004/005. This feature only transports and stores existing data; it introduces no new processing purpose. See the demo warning in the UI — the deployment MUST NOT be used with real patient data.
- **Retention**: the PostgreSQL PVC has no automatic expiry. `shortcut:` no retention/erasure schedule is implemented at the storage layer; Art. 17 erasure is exercised through the existing API `DELETE` endpoints, and a PVC deletion erases the whole demo store. Add documented retention before any real data.
- **Access & audit**: clinical reads/writes continue to emit the feature 005 audit events into the same database. NetworkPolicies narrow network access to the API; they do not replace authentication. All traffic from the browser is TLS-terminated at Traefik (encryption in transit), and the API is not exposed outside the cluster.
- **Erasure / portability impact**: `kubectl delete pvc care-postgres-data` removes all demo data; the existing `DELETE` endpoints remain the per-record path. Backups are not part of this feature — `shortcut:` no backup/restore recipe, upgrade before real data.
- **Cross-feature exposure**: no patient identifier appears in any URL, log, error, analytics payload or manifest. The TLS certificate, host name, namespace and resource names contain no personal data. Secrets are referenced by name only.
- **Encryption**: in transit via HTTPS at the Ingress (cert-manager/Let's Encrypt). `shortcut:` no encryption at rest for the PostgreSQL PVC — the cluster's `local-path` StorageClass has no at-rest encryption and no database-level encryption is configured; resolve before storing real health data (constitution I).

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: `kubectl apply -f deploy/` creates all resources in namespace `care` with no error; `kubectl get pods -n care` shows the postgres StatefulSet plus both Deployments Ready.
- **SC-002**: `https://care.ai.abscin.de/` returns the frontend HTML with a valid certificate; HTTP redirects to HTTPS.
- **SC-003**: A direct request to a nested SPA route returns `index.html` (200), and a proxied API path returns the FastAPI OpenAPI document.
- **SC-004**: A fresh install waits for PostgreSQL, runs `alembic upgrade head` before uvicorn, and creates all expected tables; a clinic registered through the API survives an API pod restart.
- **SC-005**: No secret value appears in any file under `deploy/`; `grep` for JWT/DB credentials finds only `secretKeyRef` references.
- **SC-006**: NetworkPolicies are present and the API Service is unreachable from a pod in another namespace.
- **SC-007**: Both images rebuild and push from the documented commands; no `localhost:8000` string appears in the production frontend bundle.
- **SC-008**: `kubectl apply --dry-run=client -f deploy/` succeeds and a live apply against the cluster reports all resources created/configured.

## Assumptions

- The k3s cluster reachable via `KUBECONFIG=~/.kube/sommebeer` is the target; traefik, cert-manager, the `letsencrypt` ClusterIssuer, the HTTP→HTTPS HelmChartConfig and `local-path` StorageClass already exist from sommebeer and are reused, not redefined.
- DNS for `care.ai.abscin.de` → `159.173.142.230` is managed outside Git, as with `sommebeer.ai.abscin.de`.
- `ghcr.io/edorka` is the registry and the existing `~/.docker/config.json` credentials are reused; the `ghcr-pull` Secret is copied into `care`.
- Images are tagged `v0.1` for the first deploy; tag updates are a manifest edit plus `kubectl rollout restart`.
- PostgreSQL 17 is deployed in-cluster on the `local-path` StorageClass, per the constitution's production storage rule. No managed database service is available on this single-node k3s cluster.
- `CARE_API_URL` is left at its default during the image build, which Parcel inlines as `http://localhost:8000`. The nginx same-origin proxy therefore MUST rewrite the API paths the browser actually calls, and the production build MUST override `CARE_API_URL` to an empty string so `api_url(path)` yields a relative path. This is handled in the web Dockerfile with `CARE_API_URL=`.
- One API replica; horizontal scaling is out of scope. PostgreSQL is already shared, so the API Deployment could scale later without a storage change.
- No monitoring, backups, resource quotas, PodDisruptionBudgets or Helm chart — the smallest set of manifests that works, following sommebeer's `k8s/public/` flat-file convention.
