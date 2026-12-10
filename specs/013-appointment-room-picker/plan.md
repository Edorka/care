# Implementation Plan: Appointment Room Picker and Editing

**Branch**: `013-appointment-room-picker` | **Date**: 2026-12-10 | **Spec**: specs/013-appointment-room-picker/spec.md
**Summary**: Single-select room checkboxes with suitability icons, debounced availability reload, prev/next time controls, and full appointment editing.

## Technical Context

**Language/Version**: Python 3.14, React 19
**Dependencies**: none new
**Storage**: SQLAlchemy + Alembic (no migration needed)
**Testing**: pytest, node:test, Parcel build
**Constraints**: no patient data in new responses beyond existing GET; all labels via catalogs.

## Constitution Check

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | Reuse existing authenticated GET; PATCH emits audit without patient value |
| II. Hexagonal | PASS | Use case in application, save in repository port, route in infrastructure |
| III. i18n | PASS | New keys in en/es catalogs |
| IV. Brevity | PASS | No new deps; shared validation helper |
| V. SDD | PASS | spec written first |

## Structure

- backend: appointment use case update, repository save, PATCH route, schema
- frontend: AppointmentForm.jsx (shared create/edit), AppointmentView.jsx (edit), Icon.jsx additions, messages.js, styles.css, AppointmentsView confirmation link
- tests: unit + integration for PATCH

## Privacy Controls Design

PATCH emits one `update` audit event with actor and appointment id; no patient data. Availability uses existing GET which already audits reads.

## i18n Points

`field.rooms`, `icon.forbidden`, `icon.busy`, `action.prev_slot`, `action.next_slot`, `status.no_available_rooms`, `action.edit_appointment`, `link.back_to_appointments`, `section.edit_appointment` in both catalogs.

## Complexity Tracking

none
