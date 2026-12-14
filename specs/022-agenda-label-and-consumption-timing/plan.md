# Implementation Plan: Agenda label and consumption timing

**Branch**: `022-agenda-label-and-consumption-timing` | **Date**: 2026-12-14 | **Spec**: spec.md
**Summary**: Rename one catalog key to "Agenda" and gate the consumption action on the appointment start time, with the comparison in a tested helper and a one-minute tick.

## Technical Context

**Language/Version**: JavaScript (ES modules), React 19  
**Primary Dependencies**: none added  
**Storage**: none; frontend-only change  
**Testing**: `node --test frontend/test/helpers.test.mjs`, `npm run build`  
**Target Platform**: browser  
**Constraints**: tens of rows per day; one interval per mounted view

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | spec Privacy section: comparison runs on data already on screen; no new read, log or URL value |
| II. Hexagonal: no inward dependency violations | PASS | frontend only; no backend or layer change |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | `action.agenda` in en/es; catalog parity test covers both |
| IV. Brevity: every dependency justified | PASS | no dependency, no abstraction; one helper and one condition |
| V. SDD: spec approved before this plan | PASS | specs/022-agenda-label-and-consumption-timing/spec.md |

## Project Structure

```text
frontend/src/
  LocalPanel.jsx              button label key
  AppointmentsView.jsx        due check on the consumption action, minute tick
  patients_view_helpers.js    is_due(starts_at, now)
  messages.js                 action.view_all -> action.agenda
frontend/test/
  helpers.test.mjs            is_due cases
```

## Privacy Controls Design

No data path changes: the row already shows the start time, and the condition only hides a button. No new request is issued for hidden rows.

## i18n Points

`action.agenda` ("Agenda" / "Agenda") replaces `action.view_all`; both catalogs updated together and checked by the parity test.

## Complexity Tracking

None.
