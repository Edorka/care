# Feature Specification: Catalog Forms

**Feature Branch**: `010-catalog-forms`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: Create forms to register rooms, patients, and workers (with specialty) from the existing management views, using the `POST` endpoints already implemented by the backend.

## User Stories

### User Story 1 – Register rooms, patients, and workers (Priority: P1)

An authenticated user with the `owner` role fills out a form in the management view and the new item appears in the list without reloading the page.

**Why this priority**: the `POST` endpoints have existed since feature 005 but there is no way to use them from the interface; without forms the catalog can only be populated via API.

**Independent Test**: from `/clinic/centro/rooms`, fill in code and name, submit, and verify that the room appears in the list; repeat with `patients` and `workers`.

**Acceptance Scenarios**:

1. **Given** the `rooms` view, **When** valid `code` and `name` are submitted, **Then** `POST /clinic/locals/{url_name}/rooms` is called and the new room appears in the list without reloading.
2. **Given** the `patients` view, **When** a valid `clinical_record_number` is submitted, **Then** `POST /clinic/locals/{url_name}/patients` is called and the patient appears in the list.
3. **Given** the `workers` view, **When** `name` and `specialty` are submitted, **Then** `POST /clinic/locals/{url_name}/workers` is called and the worker appears in the list with their translated specialty.
4. **Given** a successful submission, **When** it finishes, **Then** the form is cleared and a cataloged confirmation message is shown.
5. **Given** the `patients` view, **Then** the real patients from the `GET .../patients` endpoint are listed; today's agenda stops being the only content of that view.
6. **Given** any management view, **When** the form is submitted, **Then** the button is disabled during the request and re-enabled when it finishes.

### User Story 2 – Errors without exposing clinical data (Priority: P1)

Backend failures are shown as cataloged messages, never as the raw response body.

**Why this priority**: constitution I forbids patient data in errors, and the backend returns `clinical_record_number` inside the `detail` in some conflicts.

**Independent Test**: force a 409 (duplicate medical record number) and a 403 (user without owner role) and verify that only a cataloged message is shown, without the submitted value or IDs.

**Acceptance Scenarios**:

1. **Given** a `409` for a duplicate medical record number, **When** the error is shown, **Then** only a cataloged `message_id` appears; the backend `detail` is not rendered and the submitted value does not appear in the DOM.
2. **Given** a `403` for lacking the `owner` role, **When** the error is shown, **Then** a generic cataloged message appears without revealing the internal reason.
3. **Given** a `401`, **When** the response is received, **Then** the tokens are cleared and a redirect to `/login` with `status.session_expired` happens.
4. **Given** a network error or a `5xx`, **When** the error is shown, **Then** `status.generic_error` appears; `console.log` is not used with the form fields.
5. **Given** a `422` validation error, **When** the error is shown, **Then** the `detail` array with the field locations is not rendered.

### User Story 3 – Localized specialty selector (Priority: P2)

The specialty field offers the four valid domain options with translated labels.

**Why this priority**: a free-text field would produce `400`/`422` and force the user to know the internal values.

**Independent Test**: the selector shows exactly four options, with distinct labels in `en` and `es`, and sends the enum value to the backend.

**Acceptance Scenarios**:

1. **Given** the `workers` form, **Then** the `specialty` field is a `select` with exactly `administrative`, `auxiliar`, `orthodontist`, and `dentist`.
2. **Given** the selector, **Then** each option uses `t(locale, "specialty.<valor>")` and the `select` has its cataloged label and its own `id`/`name`.
3. **Given** the submission, **When** the body is built, **Then** the enum value is sent, not the translated label.

## Edge Cases

- `ManagementView` currently omits the `fetch` when `section === "patients"` and shows `AgendaPanel`; the loading must be extracted to a reusable function and `patients` must list real data.
- The `POST`s require the `owner` role; an authenticated user without that role receives `403`. The form is shown anyway, but the error must be generic.
- `PatientOut` exposes `clinical_record_number`, `id`, `local_id`, and `created_at`; the list must show only the medical record number and the formatted date, never the UUID in the URL.
- `RoomCreate` asks for `code` and `name`; `WorkerCreate` asks for `name` and `specialty` (plus optional `user_id`, which is not exposed in the form).
- `Field` in `App.jsx` always marks `required`; it is valid for the four text fields. The `select` needs its own accessible markup.
- A change of `url_name` while the form is open must reset the state and reload the list.
- `shortcut:` there is no editing or deletion from the interface in this feature; the `PATCH`/`DELETE` endpoints exist but are out of scope.
- `shortcut:` there is no pagination; the lists are loaded in full, as they are today.
- Today's agenda (`AgendaPanel`) remains on the `LocalPanel` home; spec 011 will replace it with real appointments.

## Requirements

### Functional Requirements

- **FR-001**: System MUST add a `CreateForm` component parameterized by `section` that defines the fields, the endpoint, and the catalog keys of each registration in a single descriptor.
- **FR-002**: System MUST reuse `Field`, `Status`, `api_url`, `authenticated_get`, and `use_locale` from `App.jsx` without duplicating session, locale, or URL-building logic.
- **FR-003**: System MUST implement the forms for `rooms` (`code`, `name`), `patients` (`clinical_record_number`), and `workers` (`name`, `specialty`).
- **FR-004**: System MUST render `specialty` as a `select` with the four domain options and labels `t(locale, "specialty.<valor>")`.
- **FR-005**: System MUST submit the forms with authenticated `POST` (`Authorization: Bearer`, `Accept-Language: <locale>`, `Content-Type: application/json`) to the section's existing endpoint.
- **FR-006**: System MUST reload the section's list after a `201`, clear the form, and show a cataloged confirmation message.
- **FR-007**: System MUST disable the submit button while the request is in flight.
- **FR-008**: System MUST converge `401` into `clear_tokens()` + navigation to `/login` with `state: { expired: true }`, and any other failure into a single cataloged message, **without rendering the response body**.
- **FR-009**: System MUST make `section === "patients"` load and list `GET .../patients` instead of showing only `AgendaPanel`.
- **FR-010**: System MUST extract list loading from `ManagementView` into a reusable function, so that the initial `fetch` and the refresh after creating share the same error handling.
- **FR-011**: System MUST add all new strings to the `en` and `es` catalogs of `messages.js`, with stable keys, and maintain key parity.
- **FR-012**: System MUST NOT add dependencies, new routes, changes in `backend/`, migrations, or modify `AgendaPanel`, `LocalPanel`, or `ClinicHome`.
- **FR-013**: System MUST NOT log field values to the console or to logs, in particular `clinical_record_number`.
- **FR-014**: System MUST keep `npm run build` and `node --test frontend/test/helpers.test.mjs` green.

### Key Entities

- **CreateForm**: generic per-section registration form, with field and submission state.
- **Section descriptor**: declarative definition of fields, endpoint, and catalog keys for `rooms`, `patients`, and `workers`.
- **ManagementView**: existing management view; hosts the form and the list.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category (ID / contact / health / financial) | Why needed (Art. 9 basis) |
|---|---|---|
| `clinical_record_number` | clinical identifier (health, Art. 9) | Patient registration in the site's catalog; Art. 9(2)(h) basis, provision of healthcare. Already exists in feature 005. |
| `Room.code`, `Room.name` | operational data, not personal | Identify the physical room; outside the material scope of the GDPR. |
| `Worker.name`, `Worker.specialty` | staff contact data | Identify schedulable staff; Art. 6(1)(b) staff management. Already exists in feature 005. |

No new field is added relative to the existing `RoomCreate`, `PatientCreate`, and `WorkerCreate` schemas (data minimization).

### Processing Rules

- **Purpose & lawful basis**: unchanged from feature 005; this feature only exposes in the interface registrations that already exist in the backend.
- **Retention**: unchanged; records persist while the site exists and are deleted in cascade with it.
- **Access & audit**: registrations and reads follow the backend's authentication and audit regime (`dependencies=[owner]`, `emit_audit` for patients). The frontend neither adds nor suppresses audit events.
- **Erasure / portability impact**: unchanged; the existing `DELETE`s remain the route. This feature adds no local cache of clinical data: the form state is cleared after each submission.
- **Cross-feature exposure**: no patient identifier appears in URLs, logs, analytics, or errors. Backend errors —including `409`s whose `detail` may contain the medical record number— are **never** rendered; only cataloged `message_id`s. The `clinical_record_number` travels only in the request body and is shown in the patient list, within the authenticated view. `console.log` is not used with field values.
- **Encryption**: the spec 008 deployment serves the application over HTTPS; the frontend introduces no new channel.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: The three forms create records through their existing `POST` endpoints and the list updates without reloading the page.
- **SC-002**: The specialty selector offers exactly four options with translated labels in `en` and `es`, and sends the enum value.
- **SC-003**: A `409`, `403`, `422`, `5xx`, or network error shows only a cataloged message; the `clinical_record_number` value does not appear in the error DOM or in the console.
- **SC-004**: A `401` clears the tokens and redirects to `/login` with the session-expired notice.
- **SC-005**: The patient view lists real data from `GET .../patients` instead of showing only the agenda.
- **SC-006**: All new strings are in both catalogs; the key parity test passes.
- **SC-007**: `npm run build` and `node --test` pass; no dependency is added and no file under `backend/` is modified.

## Assumptions

- The `POST`/`GET` endpoints for `rooms`, `patients`, and `workers` from feature 005 remain unchanged; this feature is **frontend only**.
- The demo user has the `owner` role (the role of the owner created during clinic registration), so the normal case is `201`.
- `Field` from `App.jsx` is suitable for the text fields; the specialty `select` is implemented with its own accessible markup.
- `Status` from `App.jsx` supports `{ kind: "error", text }` and `{ kind: "submitting" }`; it is reused unchanged.
- The `specialty.*` keys already exist in both catalogs; they are reused, not duplicated.
- `shortcut:` validation is the browser's (`required`) plus the backend's; no duplicate client-side validation is added.
- `shortcut:` editing, deletion, pagination, or a form for `resources` or `procedure-types` are not implemented; spec 011 will need procedure selectors and will reuse the `CreateForm` pattern.
