# Tasks: Resource Stock and Consumption

**Branch**: `016-resource-consumption` | **Spec**: spec.md | **Plan**: plan.md

## Domain and parsing

- [x] T001 Copied spec/plan/tasks into `specs/016-resource-consumption/`.
- [x] T002 Added `Unit` enum (`ml`, `l`, `pills`, `unit`) and `MEDICAMENT` category; en/es backend labels.
- [x] T003 Reshaped `Resource`: `gtin`, `lot`, `category`, `production_date`, `due_date`, `reception_date`, `max_units`, `units_left`, `unit`; removed `package_info`; added `reserve`/`release`.
- [x] T004 Created `backend/care/domain/gs1.py` with pure `parse_gs1` for AI 01/10/11/17, `]d2`, `<GS>`, YYMMDD century rule and `DD=00` → last day of month. No dependency. Verified against the published medical-label example `(17)251211` → 2025-12-11.
- [x] T005 Created `backend/care/domain/consumption.py` with `ConsumptionStatus` and `Consumption.mark_used()` returning released units.
- [x] T006 Extended repository ports with `ConsumptionRepository` and atomic `ResourceRepository.reserve`.

## Persistence and migration

- [x] T007 Migration `0008_resource_consumption.py` recreates `resources` with typed columns and creates `consumptions`. Demo data disposable.
- [x] T008 Updated ORM models and SQL adapters; `reserve` uses a conditional `UPDATE ... WHERE units_left >= :units` in one transaction.

## Application and API

- [x] T009 Resource CRUD + `parse_scan` with audit events.
- [x] T010 Lock on `add_appointment`/`update_appointment`, release `locked` on `delete_appointment`, `register_consumption` for partial use.
- [x] T011 `/resources` CRUD + `/resources/scan`, appointment `allocations`, consumption list/use endpoints.
- [x] T012 Backend i18n keys added in en/es.

## Frontend

- [x] T013 `ResourcesView.jsx`: table + receive form with scan preview.
- [x] T013a `BarcodeScanner.jsx`: feature-detects `BarcodeDetector` + `data_matrix`/`qr_code`, rear camera via `getUserMedia`, manual fallback always present. No barcode library.
- [x] T014 Route `/clinic/:url_name/resources` + button in `LocalPanel`.
- [x] T015 Resource allocation inputs in `AppointmentForm`, "Register consumption" modal in `AppointmentsView`.
- [x] T016 en/es frontend keys and styles.
- [x] T017 `pytest` 249 passed, `node --test` 9 passed, `npm run build` succeeds.

## Verification

- [ ] T018 Manual browser check of camera scan and consumption flows (paired browser still offline).
- [ ] T019 Deploy not requested in this step; backend and web images both need new tags when deploying.

## Post-release notes

- `shortcut:` camera scanning uses native `BarcodeDetector` only; unsupported browsers use manual entry. A WebAssembly decoder would be the first frontend dependency and needs a justified plan update.
- `shortcut:` no appointment status field; "Register consumption" is an explicit user action.
- `shortcut:` used stock is not restored on cancellation; only `locked` stock is released.

## Not done / risk

- Scanner output format verified against published GS1 examples, not a real physical scan.
- Browser check pending; build and unit/integration tests only.
