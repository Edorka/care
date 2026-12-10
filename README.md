# Care

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?logo=sqlalchemy&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Parcel](https://img.shields.io/badge/Parcel-2-DF8737?logo=parcel&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-k3s-326CE5?logo=kubernetes&logoColor=white)
![Traefik](https://img.shields.io/badge/Traefik-24A1C1?logo=traefikproxy&logoColor=white)
![cert-manager](https://img.shields.io/badge/cert--manager-Let%27s%20Encrypt-3D5969)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white)

Clinic and appointment management (dental clinics first), built privacy-first.

## How we work

Spec-driven development. Read in this order:

1. `.specify/memory/constitution.md` — the binding principles
2. `.specify/templates/` — how specs, plans and tasks are written
3. `specs/` — one folder per feature (`spec.md` → `plan.md` → `tasks.md`)
4. `AGENTS.md` — rules for AI agents (and honest humans)

No code is written without an approved spec and a plan that passes the
constitution gate.

## Frontend (demo)

`frontend/` is a Parcel + React demonstration using `react-router-dom`.
`/login` is the sign-in view, `/register` holds the clinic registration form
with a live brand-color preview and a persisted Spanish/English selector, and
`/clinic` is the post-login home showing one collapsible panel per location.
`/` redirects to `/clinic` when a session exists and to `/login` otherwise.
All other API endpoints require a bearer token obtained from `POST /login`,
refreshed with `POST /refresh`.

> Nested routes such as `/clinic/centro/workers` need the host to serve
> `index.html` for unknown paths. Parcel's dev server does this; a plain static
> `dist/` deploy needs an SPA fallback or a reverse proxy rewrite.

> **This is a simple demonstration. Do not use it with real patient data.**
> Data submitted through the form is stored by the backend; the notice in the
> UI is a warning, not a technical control.

### Run locally

Backend (from the repo root, with `.venv` installed):

```sh
CARE_JWT_SECRET=replace-with-a-long-random-key DATABASE_URL=sqlite:///./care.sqlite3 PYTHONPATH=backend .venv/bin/alembic upgrade head
CARE_JWT_SECRET=replace-with-a-long-random-key DATABASE_URL=sqlite:///./care.sqlite3 PYTHONPATH=backend .venv/bin/python -m uvicorn care.infrastructure.http.app:app --port 8000
```

Always run `alembic upgrade head` after pulling: the API will fail against an
older schema. Uvicorn does not hot-reload here, so restart it after any code
change — an old process keeps serving the old routes (e.g. a 404 on `/login`)
and the old schema. Use the same `CARE_JWT_SECRET` across restarts so issued
tokens stay valid.

Frontend (in a second shell):

```sh
cd frontend
npm install
npm start
```

Open `http://localhost:1234` to sign in, or `http://localhost:1234/register` to
register a clinic. Both paths are served by the one `index.html` entry; restart
`npm start` if an older Parcel process is still holding port 1234.
`CARE_ENV` defaults to `development`, which allows that origin via CORS.
`CARE_JWT_SECRET` is required in every environment; startup fails without it.

### Production

```sh
CARE_ENV=production \
CARE_FRONTEND_ORIGIN=https://care.ai.abscin.de \
CARE_JWT_SECRET=replace-with-a-long-random-key \
DATABASE_URL=postgresql://... \
PYTHONPATH=backend uvicorn care.infrastructure.http.app:app
```

`CARE_FRONTEND_ORIGIN` must be an explicit `https` non-local origin; startup
fails otherwise. Never use a wildcard origin. Serve the API over HTTPS — the
constitution requires encryption in transit for personal data.

If the API is on a different host, set `CARE_API_URL` to the API base URL when
building the frontend (Parcel inlines it at build time):

```sh
CARE_API_URL=https://api.example.com npm run build
```

Otherwise the dev default `http://localhost:8000` is used, and `/login`,
`/refresh` and `/clinics/register` are appended to it.

### Deployed instance

The demo is live at **<https://care.ai.abscin.de>**. DNS points
`care.ai.abscin.de` at the k3s node `159.173.142.230`, and cert-manager issued a
valid Let's Encrypt certificate for that host (HTTP-01 via the `letsencrypt`
ClusterIssuer). Traefik terminates TLS and redirects HTTP to HTTPS; nginx serves
the SPA and reverse-proxies the API same-origin.

```sh
export KUBECONFIG=~/.kube/sommebeer
kubectl -n care get certificate care-web-tls   # READY=True
kubectl -n care get pods                       # postgres, api, web
kubectl apply -f deploy/                       # full recipe, see deploy/README.md
```

The stack runs in the `care` namespace: a PostgreSQL 17 StatefulSet, the FastAPI
Deployment (with Alembic migrations in an init container), and the nginx web
Deployment. Images are published to `ghcr.io/edorka`. Secrets
(`care-secrets`, `care-postgres`, `ghcr-pull`) are created out-of-band and are
never committed.

### Dental Nomenclator

`backend/care/infrastructure/seed/nomenclator.json` contains the 301 leaf
procedures of the *CÓDIGO DE TRATAMIENTOS, ACTOS DENTALES Y NOMENCLÁTOR*
(Ilustre Consejo General de Colegios de Odontólogos y Estomatólogos de España,
first provisional version, October 2004). Source:
`https://gacetadental.com/wp-content/uploads/2025/10/Anexo-III-Nomenclator-para-odontologia.pdf`.
It is an official working document published for professional use; the versioned
file contains only codes and names of clinical acts, with no personal data. The
original PDF is not included in the repository.

To load the catalog into an existing local:

```sh
DATABASE_URL=sqlite:///./care.sqlite3 PYTHONPATH=backend \
  .venv/bin/python -m care.infrastructure.seed.dental_nomenclator centro
```

The argument is the local's `url_name`. The command prints
`created=... updated=... total=301` and is idempotent: a second run creates no
duplicates and does not change the `id` values. It works the same way with the
deployment's PostgreSQL `DATABASE_URL`.

`url_name` is only unique within a clinic, so several clinics can have a local
named `centro`. If more than one matches, the seed refuses to guess:

```sh
url_name 'centro' matches 4 locals; pass --local-id to disambiguate
```

Pass the exact UUID of the target local instead. To find it:

```sh
kubectl -n care exec statefulset/postgres -- psql -U care -d care -c \
  'SELECT c.name, l.id FROM clinics c JOIN clinic_locals l ON l.clinic_id=c.id;'
```

To run the seed inside the pod, with either form:

```sh
kubectl -n care exec deployment/api -- \
  python -m care.infrastructure.seed.dental_nomenclator centro

kubectl -n care exec deployment/api -- \
  python -m care.infrastructure.seed.dental_nomenclator \
  --local-id 00000000-0000-0000-0000-000000000000
```

> `shortcut:` the nomenclator does not provide durations, so every procedure is
> created with `duration_minutes = 30`. Each clinic should adjust them via the API.
> `shortcut:` 8 names exceed the model's 120-character limit and are shortened
> with `...`; the full code is preserved. `shortcut:` names are stored in Spanish
> in `ProcedureType.name`, following the current schema; resolve with message
> catalogs when another locale is added. The seed does not overwrite durations or
> requirements that an operator has adjusted via the API.

### Forms and appointments

The `rooms`, `patients` and `workers` management views include creation forms
that use the existing `POST` endpoints. Worker specialty is chosen from the four
domain options with translated labels. Backend errors are never shown raw: a
clinical record number conflict resolves to a catalogued message without
exposing the submitted value.

`appointments` adds appointments with a patient, procedure, worker, room, start
(in UTC) and duration (inherited from the procedure when omitted). Overlaps of
the room **or** the worker are rejected using half-open intervals
`[start, start + duration)`. Every read and write of appointments emits an audit
event because an appointment references a patient. The home agenda consumes
`GET .../appointments?date=...` instead of the previous fixed counter. Access:
the *Appointments* button below *Patients* on each local.

> `shortcut:` the overlap check scans the local's appointments linearly; there
> is an index on `(local_id, starts_at)` for when it grows.
> `shortcut:` the appointment form uses a native `<input type="datetime-local">`,
> whose display format follows the browser's UI language rather than the app's
> locale selector (native controls cannot be restyled from JS/CSS). Times shown
> in the agenda are locale-aware via `Intl.DateTimeFormat`.

## Coded with

Built with [OpenCode](https://opencode.ai) using the **Hy4** model.

Spec-driven end to end: feature specs, constitution-gated plans and task lists
under `specs/`, followed by implementation, tests and the Kubernetes recipes in
`deploy/`.
