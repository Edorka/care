# Implementation Plan: Singleton Clinic URL and Local URL Names

**Branch**: `006-singleton-clinic-url` | **Date**: 2026-12-09 | **Spec**: specs/006-singleton-clinic-url/spec.md
**Summary**: All authenticated routes move from `/clinics/{clinic_id}/...` to `/clinic/...` with the clinic derived from the token; clinic locals gain an auto-generated ASCII `url_name` slug that becomes their path segment; migration `0005` backfills and enforces per-clinic uniqueness.

## Technical Context

**Language/Version**: Python 3.12+ (stdlib `unicodedata`, `re`)  
**Primary Dependencies**: existing FastAPI, Pydantic, SQLAlchemy 2, Alembic, pytest, httpx, PyJWT. **No new dependency** — slug generation is ~8 lines of stdlib.  
**Storage**: SQLAlchemy + Alembic migration `0005` adding `clinic_locals.url_name` (nullable → backfill → non-nullable + `UniqueConstraint("clinic_id", "url_name")`); SQLite in-memory (tests), SQLite file (development), PostgreSQL (production). ORM models only in `infrastructure/`.  
**Testing**: pytest; schema via `Base.metadata.create_all` in `tests/conftest.py`; migration verified against a real sqlite file from `0004`.  
**Target Platform**: Linux server, uvicorn.  
**Constraints**: no patient data in URLs; no new dependency; authorization and audit behaviour from features 004/005 must not regress.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec Privacy section inventories `url_name` as non-personal; no new personal data; removing `clinic_id` from URLs reduces identifier exposure; patient audit events unchanged (FR-015); erasure cascade unchanged; no patient value in URLs/errors/logs |
| II. Hexagonal: no inward dependency violations | PASS | `slugify` and `url_name` live in `domain/clinic.py` (stdlib only); slug-lookup methods added to the `ClinicLocalRepository` port in `domain/`; collision resolution in `application/`; SQL and HTTP in `infrastructure/` |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | No new `message_id` — `local_not_found` and `empty_name` reused; no authored user-facing string in code; slugs are ASCII data, not localized text |
| IV. Brevity: every dependency justified | PASS | zero new dependencies; one stdlib slug function; old plural endpoints deleted rather than aliased; no abstraction for redirects; domain use cases for list/create clinics retained but left unrouted |
| V. SDD: spec approved before this plan | PASS | specs/006-singleton-clinic-url/spec.md approved; tasks derived from it |

## Project Structure

```text
backend/care/
  domain/
    clinic.py                          (+slugify, +ClinicLocal.url_name, +change_url_name)
    clinic_repository.py               (+get_by_url_name, +url_name_exists on ClinicLocalRepository)
  application/
    clinic_use_cases.py                (+slug collision resolution in add_local / update_local)
    registration_use_cases.py          (unchanged; result.local already carries url_name)
  infrastructure/
    persistence/
      models.py                        (+url_name column + mappers)
      clinic_repository_sql.py         (+get_by_url_name, +url_name_exists, +save url_name)
      clinic_registration_repository_sql.py (unchanged; local_to_model carries url_name)
    http/
      app.py                           (all authenticated routes rewritten to /clinic/...;
                                        only_owner simplified; resolve_local helper)
      schemas.py                       (+LocalOut.url_name, +RegistrationOut.url_name)
migrations/versions/
  0005_local_url_name.py

tests/
  conftest.py                          (+url_name in fixtures/helpers)
  unit/
    test_clinic.py                     (+slugify, +url_name on register/rename)
    test_clinic_use_cases.py           (+collision suffix, +rename slug)
  contract/
    test_clinic_repository_contract.py (+get_by_url_name, +url_name_exists, +cross-clinic slugs)
  integration/
    test_clinic_api.py                 (URLs rewritten)
    test_clinic_registration_api.py    (URLs rewritten, +url_name assertions)
    test_login_api.py                  (URLs rewritten)
    test_clinic_catalog_api.py         (URLs rewritten to slug segments)
    test_audit_events.py               (URLs rewritten; audit assertions unchanged)
```

## Design Decisions

**Slug generation.** `slugify(value)` in `domain/clinic.py`: `unicodedata.normalize("NFKD", value)`, drop combining marks, encode to ASCII ignoring the rest, lowercase, substitute `[^a-z0-9]+` with `-`, strip `-`. Empty result raises `EmptyName`. Truncate to 120 chars on the last hyphen boundary. No `python-slugify` dependency — this is 8 lines and the accent behaviour needed for Spanish names is covered by NFKD. `ClinicLocal.register` and `rename` call it; `change_url_name` exists only so the use case can apply a collision suffix.

**Collision resolution.** The use cases own it, not the repository and not a DB default. `unique_url_name(locals_, clinic_id, name, excluding_id)` in `application/clinic_use_cases.py` calls `slugify(name)` then loops with `url_name_exists(clinic_id, candidate, excluding_id)` appending `-2`, `-3`, … until free. Called by `add_local` and `update_local` (on rename). This keeps SQLite/PostgreSQL behaviour identical and avoids a race-prone read-then-write in the adapter. `url_name_exists` takes `excluding_id` so a rename that produces the same slug is not treated as a conflict with itself.

**Repository additions.** `ClinicLocalRepository` gains `get_by_url_name(clinic_id, url_name) -> ClinicLocal` and `url_name_exists(clinic_id, url_name, excluding_id) -> bool`. `SqlClinicLocalRepository.get_by_url_name` selects by both `clinic_id` and `url_name` and raises `LocalNotFound` on a miss — cross-clinic slugs therefore cannot resolve. `save` now assigns `url_name`. `_model_or_raise` keeps its UUID-based behaviour for internal use.

**URL layout.** All authenticated routes become `/clinic`, `/clinic/locals`, `/clinic/locals/{url_name}`, and `/clinic/locals/{url_name}/<collection>[/{entity_id}]`. `only_owner` becomes a pure role check — with no `clinic_id` in the path there is nothing to compare, and every use case receives `principal.clinic_id` explicitly. A single `resolve_local(url_name, session, principal)` helper in `app.py` calls `get_by_url_name(principal.clinic_id, url_name)` and returns the `ClinicLocal`; every catalogue route passes `local.id` to the unchanged catalogue use cases. This preserves feature 005's `local_id` repository filters — the slug is only a lookup key.

**Deleted routes.** `GET /clinics`, `POST /clinics`, `GET/PATCH/DELETE /clinics/{clinic_id}` and all `/clinics/{clinic_id}/...` routes are removed. Their use cases (`create_clinic`, `list_clinics`, etc.) and repository methods stay — deleting domain code nobody asked to delete would be speculative pruning. `POST /clinics/register` remains public and is the only plural path. No aliases or redirects (spec Assumption).

**DTOs.** `LocalOut.url_name: str`; `RegistrationOut.url_name: str`. `LocalCreate`/`LocalUpdate` are unchanged on purpose — Pydantic's default behaviour ignores an unexpected `url_name` field rather than accepting it, so clients cannot set the slug. `ClinicOut` keeps `id`.

**Migration `0005`.** `op.add_column("clinic_locals", sa.Column("url_name", sa.String(120), nullable=True))`, then a Python backfill: iterate `SELECT id, clinic_id, name FROM clinic_locals ORDER BY name, id`, compute the same `slugify` + suffix rule in the migration itself (the migration cannot import application code that may change later), `UPDATE` each row, then `op.alter_column(..., nullable=False)` and `op.create_unique_constraint("uq_clinic_locals_url_name", "clinic_locals", ["clinic_id", "url_name"])`. For SQLite, `alter_column` is a batch operation (`op.batch_alter_table`), matching Alembic's SQLite requirements. `downgrade` drops the constraint then the column. No new tables. The migration's `slugify` differs from the domain's in exactly one way: a name that yields an empty slug gets the literal fallback `local` instead of raising `EmptyName`, so a legacy row can never abort the upgrade; new registrations still reject such names.

**Tests.** Every existing integration test's URL strings are rewritten to the singleton form; helper functions in `tests/` are updated to carry `url_name`. New unit tests cover the slug cases (accents, punctuation, empty result, truncation). New contract tests cover `get_by_url_name` scoping and `url_name_exists` with `excluding_id`. New integration tests cover collision suffixes, rename invalidation, cross-clinic slug isolation, UUID rejection, and the absence of removed paths in OpenAPI. Audit assertions from feature 005 are unchanged in count and content.

## Privacy Controls Design

`url_name` is derived from a business name and contains no personal or health data; it is safe to place in a URL. No new personal data is collected and no patient field moves. All clinical reads/writes still go through `catalog_use_cases` and emit the same `AuditEvent`s with the token's `sub` as actor — the slug lookup happens before those use cases and never enters an audit row. Removing `clinic_id` from paths reduces identifier exposure rather than adding it. Errors still resolve stable ids only; `local_not_found` is returned for a slug belonging to another clinic so existence does not leak. Erasure of a clinic still cascades to locals, slugs and catalogue rows. `shortcut:` encryption at rest for identifying patient data remains scoped to the feature that introduces patient names, as documented in spec 005.

## i18n Points

No new `message_id`: `local_not_found` (404) and `empty_name` (422) already exist in both `en` and `es`. `slugify` produces ASCII data, not localized text — the data model stores a code-like slug and the original `name` remains available for locale-aware display. No hardcoded user-facing string is added anywhere. Adding a locale still requires only a new catalog.

## Complexity Tracking (only if a constitution violation is taken)

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Python backfill logic inside migration `0005` | Existing rows need a slug derived from their name, with the same collision rule as the application, before the column can become non-nullable | A SQL-only backfill cannot NFKD-fold accents or resolve suffixes portably across SQLite and PostgreSQL; a raw constant slug would violate per-clinic uniqueness |
| Two new methods on `ClinicLocalRepository` | Slug lookup and collision detection are consumed by application use cases | Doing the lookup in `app.py` directly against the SQL model would invert the dependency direction (constitution II) |
| `change_url_name` on `ClinicLocal` | The use case must apply a collision suffix to an entity that already has a slug | Mutating the dataclass attribute directly from `application/` would bypass the domain's invariant that `url_name` derives from `name` |

## Constitution Check (re-check after design)

All five principles still PASS. `domain/clinic.py` imports only `re`, `unicodedata`, `dataclasses`, `uuid`; `application/clinic_use_cases.py` imports domain ports only; `infrastructure/` owns SQL, Alembic and FastAPI. No new dependency. No new localized strings. No patient data in URLs — `clinic_id` is removed from them entirely. Audit events and erasure behaviour are unchanged. The removed endpoints are deleted, not aliased. Spec approved before design; tasks derived from it.
