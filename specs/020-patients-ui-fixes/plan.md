# Implementation Plan: Patients UI and Agenda Layout Fixes

**Branch**: `020-patients-ui-fixes` | **Date**: 2026-12-14 | **Spec**: specs/020-patients-ui-fixes/spec.md (draft at /home/edorka/.opencode/plan/020-patients-ui-fixes-spec.md)  
**Summary**: Fix the blank patient rows introduced in spec 018 by restoring the patient-specific label mapping; add an in-input clear (X) button that resets search synchronously; lay out day navigation and the appointment form's resource picker as compact flex rows. Frontend-only.

## Technical Context

**Language/Version**: JavaScript (React 19, JSX), Node built-in `node --test`.  
**Primary Dependencies**: none new. Reuse `react-router-dom`, `t()`, `Icon`, `shift_day` and existing CSS patterns.  
**Storage**: none; search/clear state stays component-local.  
**Testing**: `node --test` for the extracted label mapping and catalog parity; `npm run build`.  
**Target Platform**: browser; demo at `care.ai.abscin.de`.  
**Constraints**: no patient value in URLs/logs/errors; all text catalogued in en/es; no backend/dependency/route changes; resource picker change scoped to `AppointmentForm`.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS | Spec inventories only the pseudonymous record number already shown by spec 018; no new data, no new endpoint; search/clear state is local; no patient value in URL/log/error; audit behaviour unchanged |
| II. Hexagonal: no inward dependency violations | PASS | Frontend-only; no backend layer touched |
| III. i18n: no hardcoded strings, locale-aware formats | PASS | X button label and day button labels added to en/es with parity test; arrow glyphs are `aria-hidden` decorations, not user-facing text; dates still `Intl`-formatted |
| IV. Brevity: every dependency justified | PASS | Zero new dependencies; clear button is a small inline button; label mapping is a small pure helper; CSS reuses existing patterns |
| V. SDD: spec approved before this plan | PASS | spec.md drafted first; tasks derived from it; artifacts move into `specs/020-patients-ui-fixes/` as T001 |

## Project Structure

```text
frontend/src/
  patient_row_label.js     (+pure label mapping for patients/workers/rooms; the regression point)
  ManagementView.jsx      (use the mapping; add in-input clear button with synchronous reset)
  AppointmentsView.jsx    (arrow buttons + labels for day navigation)
  AppointmentForm.jsx     (unchanged JSX; CSS handles the flex row)
  styles.css              (.day-navigation, .patient-search wrapper, clear button, .resource-option 4ch)
  messages.js             (+action.clear_search, action.prev_day_alt/title, action.next_day_alt/title or reuse existing keys)
frontend/test/
  helpers.test.mjs        (test patient label mapping; catalog parity for new keys)
specs/020-patients-ui-fixes/
  spec.md, plan.md, tasks.md   (moved here as T001)
```

No changes to: backend, migrations, routes, consumption modal in `AppointmentsView`.

## Design Decisions

**Root cause of the bug.** Spec 018 replaced the patient-specific branch in `item_label` with the generic `return { main: item.code, meta: item.name }`. A `Patient` has neither field, so both are `undefined` and React renders empty `<span>`s inside bordered `<li>`s — exactly "rows without text". Fix: extract a pure `row_label(locale, section, item)` into `patient_row_label.js` with an explicit `patients` branch returning `item.clinical_record_number`, keep the workers/rooms branches unchanged, and export it for `node --test`.

**Clear button without stale debounce.** The debounce effect is `useEffect(() => { const timer = setTimeout(() => setDebouncedQuery(query), 300); return () => clearTimeout(timer); }, [query])`. A clear action setting both `query` and `debounced_query` to `""` causes that effect to re-run with `query=""`, scheduling `setDebouncedQuery("")` again — harmless, but if the user types again within 300 ms the old timer is already cleaned up by React. To be explicit and immediate, the clear handler sets both states in one event; no extra timer ref is needed because the effect cleanup cancels the pending timer on each `query` change. Focus: give the input a `ref` and call `inputRef.current?.focus()` after clearing.

**Button placement.** Wrap the input in `<div className="patient-search">` with `position: relative`; the clear `<button type="button" className="patient-search-clear">` is absolutely positioned at the trailing edge with a `×` glyph (`aria-hidden`). It renders only when `query` is non-empty. `aria-label` comes from a new catalogued `action.clear_search`.

**Day navigation.** `.day-navigation { display: flex; flex-direction: row; align-items: center; justify-content: center; gap: 0.75rem; }`. Each button keeps its `onClick` and `aria-label` (reuse `action.prev_day` / `action.next_day`, which already say "Previous day"/"Next day" and are catalogued); inside, render `<span aria-hidden="true">‹</span>` / `<span aria-hidden="true">›</span>` and add `title={t(locale, "action.prev_day")}`. No new i18n key needed for the labels; only the clear button adds one.

**Resource picker.** `.resource-option` already has `display:flex; align-items:center; gap:0.5rem`; add `flex-direction: row` explicitly and change `.resource-option input { width: 4ch; flex: none; }` (from `4rem`). The `<span>` description becomes the flex-growing item by default (`flex: 1` optional; block-level in a flex row already fills remaining space). No JSX change needed in `AppointmentForm.jsx` — CSS-only, per the user's scope.

**i18n keys** (both catalogs): add `action.clear_search` ("Clear search" / "Borrar búsqueda"). Reuse `action.prev_day` / `action.next_day` for both `aria-label` and `title`.

**Tests.** `patient_row_label.js` is pure ESM, so `helpers.test.mjs` can import and assert: patient → record number; worker → name + specialty; room → code + name; no `undefined`. Extend the existing catalog-parity test with `action.clear_search`. `npm run build` must pass.

## Privacy Controls Design

The only personal datum touched is `clinical_record_number`, already displayed by spec 018 and already audited through the existing patients/appointments reads. The clear button resets component state only — the query is never sent to the backend, logged or echoed. No new storage or cache. The `title`/`aria-label` on day buttons are static catalogued strings, not patient values.

## i18n Points

`messages.js` gains one key per catalog (`action.clear_search`). Day buttons reuse `action.prev_day` / `action.next_day` for both `aria-label` and `title`. Arrow glyphs are decorative (`aria-hidden`). Catalog parity enforced by the existing `node --test` assertion.

## Complexity Tracking

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| New `patient_row_label.js` module | The blank-row regression came from an inline mapping that had no test seam | Testing the JSX directly would need a DOM test runner; a pure module needs only `node --test` |
| In-input clear button | The user explicitly asked for a visible X and immediate reset | Relying on native `type="search"` clear is browser-specific and kept the 300 ms debounce delay |

## Constitution Check (re-check after design)

All five principles still PASS. No dependency, no backend change, no route change. New strings catalogued with parity enforced; arrows are decorative; dates still `Intl`-formatted. Spec approved before design; tasks derived; artifacts move into `specs/020-patients-ui-fixes/` as T001.

## Implementation Tasks (outline; full checklist in tasks.md)

1. Move the three spec artifacts into `specs/020-patients-ui-fixes/`.
2. Add `patient_row_label.js` and `node --test` coverage for the patient/worker/room mappings.
3. Update `ManagementView.jsx` to use the helper and add the in-input clear button with synchronous reset and focus return.
4. Update `AppointmentsView.jsx` day buttons to arrows with `aria-label`/`title`.
5. Update `styles.css` for `.day-navigation`, `.patient-search` wrapper/clear button and `.resource-option` 4ch input.
6. Add `action.clear_search` to both catalogs.
7. Run `node --test`, `npm run build`; verify visually where possible.
