# Feature Specification: Resource Stock and Consumption

**Feature Branch**: `016-resource-consumption`
**Created**: 2026-12-11
**Status**: Draft
**Input**: Evolve the existing `Resource` into a stock item with `max_units`, `units_left` and a `unit` enum (ml, l, pills, unit). Read batch identity and dates from GS1 2D codes (GTIN, lot, production date, expiry). Add a `Consumption` entity that locks units on appointment booking and is marked used when the appointment takes place, correcting `units_left` for all or part of the allocation. Include a frontend to receive/scan resources and register consumption.

## User Stories

### User Story 1 – Receive resources from a GS1 2D scan (P1)

A clinic worker scans or pastes a GS1 DataMatrix/QR element string and the system prefills GTIN, lot, production date and expiry; the worker enters `max_units` and `unit` manually because GS1 does not encode packaging quantity.

**Why this priority**: it is the only way to get batch data without manual typing, and the existing `Resource` already stores a barcode but never decodes it.

**Independent Test**: pasting `]d201034531200000111719112510ABCD1234` prefills GTIN `03453120000011`, production `2011-11-25`, expiry `2019-11-25` and lot `ABCD1234`; after entering `max_units=20, unit=pills` the resource is stored with `units_left=20`.

**Acceptance Scenarios**:

1. **Given** a valid GS1 element string with AI 01/10/11/17, **When** scanned, **Then** GTIN, lot, production date and expiry are extracted and shown for confirmation.
2. **Given** `]d2` prefix, `<FNC1>` or `<GS>` (`\x1d`) separators, **Then** the parser strips them and still decodes all present AIs.
3. **Given** a malformed code or unsupported AI, **Then** a translated `invalid_gs1` message is shown and nothing is prefilled.
4. **Given** `max_units` and `unit`, **When** saved, **Then** `units_left` equals `max_units` and the resource appears in the list.
5. **Given** a due date before the production date, **Then** `invalid_resource_dates` is returned.
6. **Given** a medical-product label using `(17)251211`, **Then** the parsed expiry is 11 December 2025; given legacy `(17)241200`, **Then** the parsed expiry is 31 December 2024 (last day of month).

### User Story 2 – Track stock with max_units, units_left and unit (P1)

Each resource shows its maximum units, remaining units and unit of measure; stock can be listed and inspected per local.

**Why this priority**: this is the "keep track of" part of the request and the source of truth for reservations.

**Independent Test**: a resource with `max_units=20`, `unit=pills`, after a 5-unit lock shows `units_left=15`.

**Acceptance Scenarios**:

1. **Given** a resource, **Then** `max_units`, `units_left`, `unit`, GTIN, lot, production date and due date are visible in the frontend.
2. **Given** `units_left`, **Then** `0 <= units_left <= max_units` is enforced at every mutation.
3. **Given** an expired resource (due date in the past), **Then** it is still readable and listable; expiry is highlighted but not hidden.
4. **Given** no GS1 scan, **Then** the worker may enter GTIN and lot manually.

### User Story 3 – Lock units when booking an appointment (P1)

Booking an appointment creates one `Consumption` row per chosen resource with status `locked`, `reserved_at` set, and immediately decrements the resource's `units_left` atomically so stock cannot be oversold.

**Why this priority**: without atomic locking, two appointments can reserve the same units.

**Independent Test**: booking with a 5-unit lock reduces `units_left` from 20 to 15 and creates a `locked` consumption with `units=5` and non-null `reserved_at`.

**Acceptance Scenarios**:

1. **Given** an appointment form, **When** booking, **Then** the worker selects one or more resources and a positive unit count for each.
2. **Given** a lock, **Then** a `Consumption(status=locked, units=n, reserved_at=now)` is stored and `units_left` is decremented by `n` in the same transaction.
3. **Given** `units_left < n`, **Then** the booking is rejected with a translated `insufficient_units` error and no consumption is created.
4. **Given** two concurrent bookings for the last 5 units, **Then** only one succeeds; the other gets `insufficient_units`.
5. **Given** one appointment, **Then** multiple consumption rows (one per resource) may exist.

### User Story 4 – Register actual use when the appointment takes place (P1)

An explicit "Register consumption" action on the appointment converts `locked` consumptions to `used`, records `used_at`, lets the worker adjust units to the amount actually used (all or part of the allocation), and returns the difference to `units_left`.

**Why this priority**: it closes the stock loop — reserved units become consumed units, and unused units go back to stock.

**Independent Test**: a 5-unit lock marked used with 3 units sets `status=used`, `used_at` non-null, `units=3`, and restores 2 units so `units_left` goes from 15 to 17.

**Acceptance Scenarios**:

1. **Given** an appointment with a `locked` consumption, **When** "Register consumption" is activated, **Then** the form is prefilled with the locked units.
2. **Given** actual units (all or part), **When** saved, **Then** `status=used`, `used_at=now`, `units` is updated to the actual amount, and `units_left` increases by `(locked − used)`.
3. **Given** actual units equal to locked units, **Then** `units_left` is unchanged.
4. **Given** actual units greater than locked units, **Then** the request is rejected with `insufficient_units`; `units_left` can only grow, never beyond `max_units`.
5. **Given** an already `used` consumption, **Then** registering again is rejected with a stable `consumption_already_used` error.
6. **Given** a cancelled/deleted appointment with `locked` consumptions, **Then** those rows are deleted and their units restored to `units_left`.
7. **Given** a cancelled/deleted appointment with `used` consumptions, **Then** stock is NOT restored (used stock stays consumed).

### User Story 5 – Frontend to receive and inspect resources (P2)

A protected Resources view lists resources for the local and offers a receive form with camera scanning (where supported) plus a manual GS1 text field; it is reachable from the clinic home local panel.

**Why this priority**: the backend is useless for daily tracking without a screen.

**Independent Test**: `/clinic/centro/resources` lists the local's resources with all typed fields and a "Receive resource" button that opens the form; on a browser with `BarcodeDetector`, the camera button decodes a GS1 DataMatrix into the preview; on any browser the text field accepts the same string.

**Acceptance Scenarios**:

1. **Given** `/clinic/:url_name/resources`, **Then** a table lists category, GTIN, lot, production/due dates, `max_units`, `units_left` and `unit`.
2. **Given** the receive form, **Then** pasting a GS1 string previews parsed fields before saving.
3. **Given** a browser where `BarcodeDetector` exists and supports `data_matrix`/`qr_code`, **Then** a camera button opens the rear camera (`getUserMedia`, environment facing mode), decodes frames and fills the same preview; the camera stream stops when the form closes.
4. **Given** a browser without that API (e.g. iOS Safari, Firefox), **Then** the camera button is not shown and the manual text field remains fully usable; no new dependency is added.
5. **Given** a camera decode failure, **Then** a translated status message is shown and the user can still paste the code manually.
6. **Given** the appointment form, **Then** the worker can pick resources and units to lock.
7. **Given** an appointment with consumptions, **Then** a "Register consumption" action is available.
8. **Given** any new visible text, **Then** it resolves from the en/es catalogs.

## Edge Cases

- GS1 dates use YYMMDD with a 49-years-past / 50-years-future century window. Legacy labels used `DD=00` to mean "day unspecified" (e.g. `(17)241200` = December 2024); as of January 2025 GS1 requires a full date. The parser resolves `DD=00` to the last day of that month (per GS1) so both forms work. Real-world samples on medical labels use `(01)` GTIN, `(10)` lot and `(17)` expiry — e.g. `(17)251211` means 11 December 2025, not 25 December 2011.
- AI 10 (lot) is variable length; a following AI must be separated by `<GS>` (`\x1d`). The parser must handle both fixed-length AIs concatenated directly and variable-length AIs followed by a separator.
- A code with no AIs 01/10/11/17 still parses but yields empty fields; the worker must fill GTIN and lot manually.
- `unit` is fixed on the resource; a consumption uses the resource's unit, no conversion between ml and pills.
- Deleting a resource that still has `locked` consumptions is rejected or cascades with stock release; choose one and document it.
- Renaming/reusing a `url_name` does not affect resource identity; resources are scoped by `local_id`.
- All GS1 and consumption errors use stable catalogued `message_id`s; no raw scanner input appears in an error or log.
- No patient identifier enters the resource or consumption tables, URLs, logs or audit payloads.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add `MEDICAMENT` to `ResourceCategory` with an en/es display label.
- **FR-002**: `Resource` MUST carry `gtin: str`, `lot: str`, `category`, `production_date: date | None`, `due_date: date | None`, `reception_date: date`, `max_units: int > 0`, `units_left: int` (`0 <= units_left <= max_units`) and `unit: Unit` enum (`ml`, `l`, `pills`, `unit`).
- **FR-003**: `Resource.package_info` MUST be removed; its data is replaced by the typed fields above.
- **FR-004**: System MUST add a pure `parse_gs1(raw: str)` domain function decoding AI 01 (GTIN, 14 digits), 10 (lot, up to 20 chars), 11 (production date), 17 (expiry); it MUST handle `]d2` prefix, FNC1/`<GS>` separators and the GS1 century rule, and MUST NOT require a new dependency.
- **FR-005**: The receive endpoint MUST accept a scanned raw string, prefill parsed fields and require manual `max_units` and `unit`; GS1 MUST NOT be the source of `max_units`.
- **FR-006**: System MUST add a `Consumption` entity with `appointment_id`, `resource_id`, `units > 0`, `status: locked | used`, `reserved_at: datetime | None`, `used_at: datetime | None`.
- **FR-007**: Booking an appointment MUST create `locked` consumptions and decrement `units_left` atomically in the same transaction; insufficient stock MUST reject the booking with `insufficient_units`.
- **FR-008**: The "Register consumption" action MUST set `used_at`, change status to `used`, allow `units <= locked units`, update `units` to the actual amount, and return `(locked − used)` to `units_left` without exceeding `max_units`.
- **FR-009**: Deleting/cancelling an appointment MUST delete its `locked` consumptions and restore their units; `used` consumptions MUST NOT restore stock.
- **FR-010**: A migration MUST evolve `resources` into the new shape and add the `consumptions` table; no patient data is stored in either.
- **FR-011**: Every clinical stock read/write MUST emit an audit event with the actor id and no patient value.
- **FR-012**: All new user-facing text MUST resolve from en/es catalogs; all dates MUST be locale-formatted in the frontend.
- **FR-013**: System MUST add a protected resources route and view plus consumption controls in the appointment form; no new frontend dependency.
- **FR-014**: The receive form MUST feature-detect `BarcodeDetector` with `data_matrix` and `qr_code` support; where available it MUST offer rear-camera capture via `getUserMedia` and feed decoded `rawValue` into the preview. Where unavailable, a manual text field MUST remain the universal fallback. No barcode library dependency is added.
- **FR-015**: System MUST add unit tests for the GS1 parser and integration tests for lock/use/release, including a concurrency case for atomic decrement.

## Key Entities

- **Resource**: stock item with GS1 identity, typed dates, `max_units`, `units_left` and `unit`.
- **Consumption**: appointment↔resource allocation with status `locked`/`used`, `reserved_at`, `used_at`.
- **Gs1Fields / parse_gs1**: pure decoder of GTIN, lot, production date and expiry from a GS1 element string.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category | Why needed (Art. 9 basis) |
|---|---|---|
| Resource GTIN, lot, category, dates, units, unit | non-personal product/stock data | Identify and track consumables and medicaments; outside GDPR material scope. |
| Consumption status, units, timestamps | non-personal operational data | Record stock reservation and use per appointment; no patient value. |
| Appointment / actor id | operational + staff id | Link consumption to an appointment and audit the actor; Art. 6(1)(b)/(f). |

No patient record is read, displayed or referenced by this feature. No `clinical_record_number`, patient `id`, diagnosis, note or contact data appears in a resource or consumption row, URL, log, error or audit payload.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b)/(f) for stock management and staff actions; Art. 9 is not triggered — no clinical data is processed.
- **Retention**: stock and consumption rows persist as operational records; no new client-side storage. Deleting a clinic cascades to locals, then resources and consumptions; appointment deletion releases `locked` stock and deletes those rows.
- **Access & audit**: every resource and consumption read/write emits an `AuditEvent` with the token's `sub` as actor; no patient value is in the event. Appointment reads already emit audit events; the new stock mutations add their own.
- **Erasure / portability impact**: unchanged for patients — consumptions hold no patient data, so erasing a patient does not touch them. Erasing a local cascades its stock.
- **Cross-feature exposure**: scanner strings and parsed values are never logged or echoed in errors; only stable `message_id`s are returned. No patient value reaches a URL, log, analytics payload or DOM.
- **Encryption**: unchanged; HTTPS in transit in production. No field-level encryption needed because no identifying patient data is introduced.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: Scanning the GS1 example prefills all four fields correctly; malformed input yields `invalid_gs1`.
- **SC-002**: A resource round-trips `max_units`, `units_left`, `unit`, GTIN, lot and both dates.
- **SC-003**: Booking decrements `units_left` by the locked amount and creates a `locked` consumption with `reserved_at`; insufficient stock is rejected atomically.
- **SC-004**: Registering use sets `status=used`, `used_at`, updates `units`, and restores the unused difference to `units_left`.
- **SC-005**: Deleting an appointment restores `locked` units but not `used` units.
- **SC-006**: `pytest` and `npm run build` pass; catalog parity holds; no patient value appears in any new row, URL, log or error.

## Assumptions

- GS1 2D scanners transmit the raw element string (optionally `]d2`-prefixed, with FNC1/`<GS>` as `\x1d`); the parser works on that string. `BarcodeDetector.rawValue` is this same decoded string. A real scanner sample should be verified during implementation.
- Camera scanning uses the native `BarcodeDetector` API only, with a manual text field as fallback. It works on Chrome Android/Samsung Internet; iOS Safari, Firefox and desktop Chrome on Windows lack it by default. Adding a WebAssembly decoder (e.g. zxing-wasm) is explicitly out of scope for this version — the manual field covers those browsers without a dependency.
- `units_per_box`/packaging quantity is not encoded in GS1 and is entered manually as `max_units` at reception.
- "Register consumption" is an explicit user action on the appointment, not a time-based scheduler; no appointment status field is added.
- One consumption row targets one resource; an appointment may have several.
- Used stock is not restored on cancellation; only `locked` stock is released.
- The existing `resources` table and its demo data are disposable — no live data migration concern (user confirmed).
- Specs are drafted in `.opencode/plan/` during Plan mode and copied to `specs/016-resource-consumption/` at implementation time.
