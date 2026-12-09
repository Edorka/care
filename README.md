# Care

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

`frontend/` is a Parcel + React demonstration of `POST /clinics/register`. It
shows a live preview of the clinic's brand color, a persisted Spanish/English
selector, and the registration form.

> **This is a simple demonstration. Do not use it with real patient data.**
> Data submitted through the form is stored by the backend; the notice in the
> UI is a warning, not a technical control.

### Run locally

Backend (from the repo root, with `.venv` installed):

```sh
DATABASE_URL=sqlite:///./care.sqlite3 PYTHONPATH=backend .venv/bin/alembic upgrade head
DATABASE_URL=sqlite:///./care.sqlite3 PYTHONPATH=backend .venv/bin/python -m uvicorn care.infrastructure.http.app:app --port 8000
```

Frontend (in a second shell):

```sh
cd frontend
npm install
npm start
```

Open `http://localhost:1234`. `CARE_ENV` defaults to `development`, which allows
that origin via CORS.

### Production

```sh
CARE_ENV=production \
CARE_FRONTEND_ORIGIN=https://care.ai.abscin.de \
DATABASE_URL=postgresql://... \
PYTHONPATH=backend uvicorn care.infrastructure.http.app:app
```

`CARE_FRONTEND_ORIGIN` must be an explicit `https` non-local origin; startup
fails otherwise. Never use a wildcard origin. Serve the API over HTTPS — the
constitution requires encryption in transit for personal data.

If the API is on a different host, set `CARE_API_URL` when building the
frontend (Parcel inlines it at build time):

```sh
CARE_API_URL=https://api.example.com/clinics/register npm run build
```

Otherwise the dev default `http://localhost:8000/clinics/register` is used.

