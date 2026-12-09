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

`frontend/` is a Parcel + React demonstration. `/` is a sign-in view and
`/register` holds the clinic registration form with a live brand-color preview
and a persisted Spanish/English selector. All other API endpoints require a
bearer token obtained from `POST /login`, refreshed with `POST /refresh`.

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

