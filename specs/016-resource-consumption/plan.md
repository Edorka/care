# Implementation Plan: Resource Stock and Consumption

**Branch**: `016-resource-consumption` | **Date**: 2026-12-11 | **Spec**: `.opencode/plan/016-resource-consumption-spec.md`
**Summary**: Evolve `Resource` into a stock item with unit-of-measure and remaining units, decode GS1 2D codes, and lock/use stock through appointments with atomic unit accounting and a frontend.

## Technical Context

- Language/Version: Python 3.14, React 19 + Parcel, `react-router-dom` v7.18.7.
- Primary dependencies: none added. GS1 parsing is a hand-written pure function; no barcode library.
- Storage: SQLAlchemy + Alembic — SQLite in-memory (tests), SQLite file (dev), PostgreSQL (prod). ORM models only in `infrastructure/`.
- Testing: pytest (unit + integration) and `node:test` + `npm run build`.
- Target platform: Linux / existing k3s demo deployment.
- Constraints: constitution I–V; atomic stock decrement; no patient data anywhere.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | No patient data in stock/consumption; audit events actor-only; Privacy section filled. |
| II. Hexagonal | PASS | Pure GS1 parser in `domain/`; ports in `domain/`+`application/`; ORM only in `infrastructure/`. |
| III. i18n | PASS | All labels and errors via en/es catalogs; dates via `Intl.DateTimeFormat`. |
| IV. Brevity | PASS | No new dependency; evolve `resources` table instead of a parallel Batch entity. |
| V. SDD | PASS | Spec drafted before this plan; copied to `specs/016-.../` before implementation. |

## Project Structure

```text
backend/care/
  domain/
    clinic_catalog.py        MOD  Resource → stock fields, Unit enum, MEDICAMENT category
    gs1.py                   NEW  pure parse_gs1() + Gs1Fields dataclass
    consumption.py           NEW  Consumption entity + status enum + validation
    clinic_catalog_repository.py  MOD  ResourceRepository shape + ConsumptionRepository port
  application/
    catalog_use_cases.py     MOD  resource CRUD + receive_from_scan()
    appointment_use_cases.py MOD  lock on add, release on delete, register use
    ports.py                 MOD  audit action constants if needed
  infrastructure/
    http/schemas.py          MOD  ResourceIn/Out + ConsumptionIn/Out + scan field
    http/app.py              MOD  /resources routes + /consumptions/use action
    http/i18n.py             MOD  invalid_gs1, insufficient_units, consumption_already_used, unit.* labels
    persistence/models.py    MOD  SqlResource new columns + SqlConsumption + mapping
migrations/versions/0008_resource_consumption.py  NEW  evolve resources, create consumptions
tests/
  unit/test_gs1.py           NEW  GS1 parser cases
  unit/test_clinic_catalog.py MOD  stock/consumption domain validation
  integration/test_resource_stock_api.py  NEW  CRUD + scan prefill
  integration/test_appointment_stock.py    NEW  lock/use/release + concurrency
frontend/src/
  ResourcesView.jsx          NEW  table + receive form (manual field always)
  BarcodeScanner.jsx        NEW  feature-detected BarcodeDetector + getUserMedia camera fallback
  messages.js                MOD  en/es keys
  routes.jsx                 MOD  /clinic/:url_name/resources route
  LocalPanel.jsx             MOD  link to Resources
  AppointmentForm.jsx        MOD  resource+units pickers
  AppointmentsView.jsx       MOD  "Register consumption" action
  styles.css                 MOD  resource table + consumption form styles
```

## Design Decisions

**GS1 parser.** `parse_gs1(raw)` strips `]d2`, replaces `\x1d`/FNC1 with separators, walks AIs: `01`→14 digits (GTIN), `10`→alphanumeric until separator or end (max 20), `11`/`17`→6-digit YYMMDD with the GS1 49-back/50-forward century rule, `DD=00`→last day of month (legacy labels; GS1 requires full dates from Jan 2025). Unknown AIs are ignored. Malformed fixed-length data raises a stable error. Pure function, no dependency, fully unit-tested. Format verified against real medical-product label examples (eb-med article): `(01)` GTIN, `(10)` lot, `(17)` expiry, e.g. `(17)251211` → 2025-12-11.

**Camera scanning.** `BarcodeScanner.jsx` feature-detects `BarcodeDetector` and checks `getSupportedFormats()` includes `data_matrix`/`qr_code`. When available it opens the rear camera with `getUserMedia({ video: { facingMode: 'environment' } })` (HTTPS only — already satisfied), copies frames to a canvas and calls `detector.detect(frame)`; the first `rawValue` feeds the same preview the manual field uses. The stream is stopped on unmount/close. Where the API is absent (iOS Safari, Firefox, desktop Chrome on Windows), the camera button is hidden and the manual text field is the only input. No barcode library is added — constitution IV requires justification for a dependency, and the manual fallback covers unsupported browsers without one.

**Stock accounting.** `add_appointment` runs inside one DB transaction: validate stock for each requested resource, then `UPDATE resources SET units_left = units_left - :n WHERE id = :id AND units_left >= :n`; if rowcount is 0 → `insufficient_units` and rollback. Insert `Consumption(status=locked, units=n, reserved_at=now)`. `delete_appointment` releases all `locked` consumptions (`units_left += units`) and deletes them; `used` rows stay. "Register consumption" validates `actual <= locked`, sets `status=used`, `used_at=now`, `units=actual`, `units_left += (locked - actual)` in one transaction; `units_left` cannot exceed `max_units`.

**Migration.** `0008` renames/rewrites `resources` columns (`barcode`→`gtin`, add `lot`, `production_date`, `max_units`, `units_left`, `unit`; drop `package_info`), adds `consumptions` with FK to appointments/resources. Demo data is disposable per user — no backfill of `package_info` required. `downgrade` restores the old shape.

**No patient data.** Stock and consumption rows reference `local_id`, `appointment_id`, `resource_id` only — no patient identifier. Audit events carry actor id and entity type/id, never patient values.

## Privacy Controls Design

Resource and consumption tables hold operational product data only. Every read/write emits an `AuditEvent` with the actor id from the token. Scanner strings are never logged or echoed; errors return `message_id`s. Deleting a clinic cascades locals→resources→consumptions; appointment deletion releases `locked` stock. HTTPS in transit; no field-level encryption needed (no identifying patient data introduced).

## i18n Points

Backend keys: `invalid_gs1`, `insufficient_units`, `consumption_already_used`, `invalid_units`, `category.medicament`, `unit.ml`/`unit.l`/`unit.pills`/`unit.unit` in en/es. Frontend keys: resource table headers, receive form labels, camera button/label, scan failure status, consumption action and status labels. Extend `helpers.test.mjs` parity test automatically covers new keys; dates formatted with `Intl.DateTimeFormat(locale)`.

## Complexity Tracking

No constitution violation taken.
