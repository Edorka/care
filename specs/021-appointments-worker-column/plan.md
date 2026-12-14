# Implementation Plan: Appointments show the worker, not the room

**Branch**: `021-appointments-worker-column` | **Date**: 2026-12-14 | **Spec**: spec.md
**Summary**: Replace the redundant Room cell with the worker's name in the grouped appointments table, adding one catalog key and removing the now-unused room key.

## Technical Context

**Language/Version**: JavaScript (ES modules), React 19  
**Primary Dependencies**: none added; the view already loads and renders the workers source  
**Storage**: none; frontend-only change  
**Testing**: `node --test frontend/test/helpers.test.mjs`, `npm run build`  
**Target Platform**: browser  
**Constraints**: one local, one worker per appointment, tens of rows per day; no new request

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | spec Privacy section: worker name already loaded; no new read, log or URL value |
| II. Hexagonal: no inward dependency violations | PASS | frontend only; no backend or layer change |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | `table.worker` added to en/es; `table.room` removed from both |
| IV. Brevity: every dependency justified | PASS | no dependency, no abstraction; one cell mapping swapped |
| V. SDD: spec approved before this plan | PASS | specs/021-appointments-worker-column/spec.md |

## Project Structure

```text
frontend/src/
  AppointmentsView.jsx   table header and row cell
  messages.js            en + es catalog keys
frontend/test/
  helpers.test.mjs       catalog parity already asserted
```

## Privacy Controls Design

No data path changes: the worker list is already fetched with the other sources and rendered from `sources.workers`; the appointments read remains the audited one. Nothing new is persisted or logged, and no value enters the URL.

## i18n Points

`table.worker` ("Worker" / "Trabajador") added to both catalogs; `table.room` removed from both because no surface uses it after the swap. Catalog parity test covers both.

## Complexity Tracking

None.
