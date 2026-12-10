# Implementation Plan: Appointments Table and Modal Forms

**Branch**: `014-appointments-table-modal` | **Spec**: specs/014-appointments-table-modal/spec.md
**Summary**: Table of appointments with edit/delete icons, create button with plus icon, modal hosting create/edit forms.

## Technical Context

Python 3.14 / React 19; no new deps; pytest + node:test + build.

## Constitution Check

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | Reuse existing authenticated endpoints; no new patient data exposure |
| II. Hexagonal | PASS | No backend changes |
| III. i18n | PASS | New keys in en/es |
| IV. Brevity | PASS | No new deps; reuse AppointmentForm |
| V. SDD | PASS | Spec first |

## Structure

- frontend: AppointmentsView (table + modal + create button), Modal.jsx (small), Icon.jsx (plus/trash), styles.css, messages.js
- remove AppointmentView.jsx route (edit via modal)

## i18n

`action.create_appointment` exists; add `action.delete_appointment`, `action.close`, `confirm.delete_appointment`, `table.time`, `table.procedure`, `table.room`, `table.patient`, `table.actions` in en/es.
