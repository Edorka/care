# Tasks: Resource Stock and Consumption

**Branch**: `016-resource-consumption` | **Spec**: spec.md | **Plan**: plan.md

## Domain and parsing

- [ ] T001 Copy `spec.md`, `plan.md`, `tasks.md` from `.opencode/plan/` into `specs/016-resource-consumption/`; set spec Status to Approved.
- [ ] T002 Add `Unit` enum (`ml`, `l`, `pills`, `unit`) and `MEDICAMENT` to `ResourceCategory` in `backend/care/domain/clinic_catalog.py`. Add `category.medicament` and `unit.*` display keys to backend en/es catalogs.
- [ ] T003 Reshape `Resource` in `clinic_catalog.py`: fields `gtin`, `lot`, `category`, `production_date`, `due_date`, `reception_date`, `max_units`, `units_left`, `unit`; remove `package_info`; validate `0 <= units_left <= max_units`, `max_units > 0`, dates ordered. Update `ensure_*` helpers and add stable errors.
- [ ] T004 Create `backend/care/domain/gs1.py` with pure `parse_gs1(raw)` → `Gs1Fields(gtin, lot, production_date, due_date)`. Decode AI 01/10/11/17; handle `]d2`, `\x1d`/FNC1 separators, YYMMDD century rule and `DD=00` (legacy `241200` → 2024-12-31); raise `InvalidGs1` on malformed fixed-length data. No dependency. Verify against real medical-label samples: `(17)251211` → 2025-12-11, `(01)` GTIN / `(10)` lot.
- [ ] T005 Create `backend/care/domain/consumption.py`: `ConsumptionStatus(locked, used)` and `Consumption` entity with `appointment_id`, `resource_id`, `units`, `status`, `reserved_at`, `used_at`; validate `units > 0`.
- [ ] T006 Extend `clinic_catalog_repository.py` with `ConsumptionRepository` port and updated `ResourceRepository` signatures.

## Persistence and migration

- [ ] T007 Add migration `0008_resource_consumption.py`: rewrite `resources` columns (`gtin`, `lot`, `production_date`, `max_units`, `units_left`, `unit`; drop `package_info`/`barcode`), create `consumptions` with FKs and index on `appointment_id`. Demo data disposable — no `package_info` backfill. Provide `downgrade`.
- [ ] T008 Update `infrastructure/persistence/models.py`: `SqlResource` new columns and JSON-free mapping; add `SqlConsumption`; update repository adapters (`clinic_catalog_repository_sql.py`) and add consumption adapter.

## Application and API

- [ ] T009 Update `catalog_use_cases.py`: resource CRUD with new fields + `receive_from_scan(raw, ...)` calling `parse_gs1` to prefill.
- [ ] T010 Update `appointment_use_cases.py`: lock on `add_appointment` (atomic conditional decrement + insert `locked` consumption), release on `delete_appointment` (`locked` only), and a `register_consumption` use case (`used_at`, status, actual units, restore difference).
- [ ] T011 Update `schemas.py` and `app.py`: `/resources` CRUD + `/resources/lookup?code=` and `POST /appointments/{id}/consumptions/{consumption_id}/use`; wire new use cases. Emit audit events for all stock writes.
- [ ] T012 Add backend i18n keys (`invalid_gs1`, `insufficient_units`, `consumption_already_used`, `invalid_units`, `category.medicament`, `unit.*`) to en/es in `i18n.py`.

## Frontend

- [ ] T013 Add `ResourcesView.jsx`: resource table + receive form with GS1 preview (GTIN/lot/dates) and manual `max_units` and `unit`. The manual GS1 text field is always present.
- [ ] T013a Add `BarcodeScanner.jsx`: feature-detect `BarcodeDetector` and `getSupportedFormats()` for `data_matrix`/`qr_code`; if supported, show a camera button that opens `getUserMedia({ video: { facingMode: 'environment' } })`, detects frames via canvas and feeds `rawValue` into the same preview; stop the stream on close/unmount. If unsupported, hide the button and rely on the manual field. No barcode library dependency.
- [ ] T014 Add `/clinic/:url_name/resources` route in `routes.jsx`; add a Resources button in `LocalPanel.jsx`.
- [ ] T015 Extend `AppointmentForm.jsx` with resource pickers and unit counts; extend `AppointmentsView.jsx` with a "Register consumption" action per appointment.
- [ ] T016 Add en/es frontend keys in `messages.js` (including camera button, scan-failure status) and styles in `styles.css`.
- [ ] T017 Run `pytest`, `node --test`, `npm run build`.

## Verification

- [ ] T018 Browser-check (if browser available): scan paste prefills, resource list, booking lock, register use, cancel release. If browser offline, note as manual check.
- [ ] T019 Deploy: build/push web image, bump `deploy/20-web.yaml`, rollout, verify bundle hashes. Backend/api image also needs a new tag because of domain/migration changes — build/push `care-api`, bump `10-api.yaml`, rollout.

## Post-release notes

- `shortcut:` the GS1 parser handles the four AIs needed here (01/10/11/17) and ignores others; extend if packaging adds relevant AIs.
- `shortcut:` no appointment status field is added; "Register consumption" is an explicit user action.
- `shortcut:` camera scanning uses native `BarcodeDetector` only; iOS Safari/Firefox/desktop Chrome-on-Windows fall back to manual entry. A WebAssembly decoder could be added later if mobile coverage is required — that would be the first frontend dependency and needs a justified plan update.
- `shortcut:` used stock is not restored on cancellation; only `locked` stock is released.

## Not done / risk

- No live-data migration concern (user confirmed demo/testing only).
- Atomic decrement relies on a conditional `UPDATE ... WHERE units_left >= :n`; verify the adapter issues it as a single statement inside the appointment transaction.
- GS1 AI format is verified against published medical-label examples (eb-med article: `(01)`/`(10)`/`(17)`, `(17)251211` → 2025-12-11, legacy `DD=00`). The exact scanner transmission (symbology prefix, FNC1 representation) still needs one real scan sample; the parser assumes standard GS1 element strings.
