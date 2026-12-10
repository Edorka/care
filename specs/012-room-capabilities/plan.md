# Implementation Plan: Room Capabilities and Frontend Refinement

**Branch**: `012-room-capabilities` | **Date**: 2026-12-10 | **Spec**: specs/012-room-capabilities/spec.md
**Summary**: Remove agenda lists, reorder the booking form, add a persistent room-procedure capability relation with a searchable checkbox editor and frontend booking filter, and re-place the demo disclaimer with a small GitHub link at 0.85em.

## Technical Context

**Language/Version**: Python 3.14 (backend); JavaScript/React 19 (frontend)  
**Primary Dependencies**: SQLAlchemy + Alembic (persistence), pytest (tests), Parcel (frontend build) — all already in use; no new dependency.  
**Storage**: SQLAlchemy + Alembic — SQLite in-memory (tests), SQLite file (dev), PostgreSQL (prod). ORM models only in `infrastructure/`.  
**Testing**: pytest (unit, contract, integration), node:test for frontend catalog helpers, `npm run build`.  
**Target Platform**: Linux server + browser.  
**Constraints**: no patient data in the new endpoints; all user-facing text from catalogs.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | spec.md Privacy section: no personal data; cascade delete with room; no audit needed |
| II. Hexagonal: no inward dependency violations | PASS | Domain entity + port; application use case; SQL adapter; HTTP adapter |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | New labels added to en + es catalogs; `link.github` aria-label via `t()` |
| IV. Brevity: every dependency justified | PASS | No new dependencies |
| V. SDD: spec approved before this plan | PASS | specs/012-room-capabilities/spec.md |

## Project Structure

```text
backend/care/
  domain/clinic_catalog.py          + RoomCapability entity
  domain/clinic_catalog_repository.py + RoomCapabilityRepository port
  application/catalog_use_cases.py  + list/replace capability use cases
  infrastructure/persistence/models.py + RoomCapabilityModel + mappers
  infrastructure/persistence/clinic_catalog_repository_sql.py + SqlRoomCapabilityRepository
  infrastructure/http/schemas.py    + capability payloads
  infrastructure/http/app.py        + GET/PUT capabilities route
migrations/versions/0007_room_capabilities.py
frontend/src/                      agenda removals, form reorder, capability UI, notice component
tests/                             unit + integration for capabilities
```

## Privacy Controls Design

No patient or health data. Capability rows reference only room and procedure IDs. Deleting a room or local cascades rows. Endpoints never include patient identifiers. No audit events emitted because no clinical data is read or written.

## i18n Points

- `field.search_procedures`, `section.capabilities`, `placeholder.no_capabilities`, `link.github` added symmetrically to `CATALOGS.en` and `CATALOGS.es`.
- New user-facing labels resolved via `t(locale, key)`; no literals in JSX.

## Complexity Tracking

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| none | — | — |
