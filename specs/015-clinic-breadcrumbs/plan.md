# Implementation Plan: Clinic Breadcrumbs

**Branch**: `015-clinic-breadcrumbs` | **Date**: 2026-12-10 | **Spec**: `.opencode/plan/015-clinic-breadcrumbs-spec.md`
**Summary**: Replace flat "Back to clinic" links with one shared, accessible breadcrumb component showing `Clinic › <local> › <section>` across all protected clinic sub-views.

## Technical Context

- Language/Version: Python 3.14 backend (untouched), React 19 + Parcel frontend, `react-router-dom` v7.18.7.
- Primary dependencies: none added. Reuse `react-router-dom` (`useLocation`, `useParams`) and existing `Link` helper.
- Storage: none. No backend, ORM or migration change.
- Testing: `node:test` (`frontend/test/helpers.test.mjs`) + `npm run build`; pytest unchanged.
- Target platform: Linux / existing web deployment.
- Constraints: constitution I–V; `data-discover="false"` on `/clinic` anchors; no patient data anywhere.

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy | PASS | No new data, no patient values; trail carries only `url_name` + premises/room labels; Privacy section in spec. |
| II. Hexagonal | PASS | Frontend-only; no backend layer touched. |
| III. i18n | PASS | All crumb + landmark labels via `t()` with en/es keys; parity test extended. |
| IV. Brevity | PASS | No new deps; one new component + one pure helper; reuse `Link` and catalogs. |
| V. SDD | PASS | Spec drafted before this plan; copied into `specs/015-.../` before implementation. |

## Project Structure

No backend change. Frontend files only:

```text
frontend/src/
  breadcrumb_trail.js  NEW   pure trail_for() helper (no JSX/router, testable by node:test)
  Breadcrumbs.jsx      NEW   shared trail component; renders h1 fallback when trail is empty
  App.jsx              MOD   Shell header renders Breadcrumbs instead of h1 for view="clinic"
  ManagementView.jsx    MOD   remove <BackLink ... link.back_to_clinic> (trail now in Shell header)
  AppointmentsView.jsx  MOD   remove <Link ... link.back_to_clinic>; drop unused Link import
  RoomView.jsx          MOD   remove <BackLink ... link.back_to_rooms> (trail now in Shell header)
  messages.js           MOD   add breadcrumb keys to en + es; remove now-unused back keys if desired
  styles.css            MOD   add .breadcrumbs/.breadcrumb rules; remove dead .back-link rule
frontend/test/
  helpers.test.mjs      MOD   add trail_for() cases + existing key-parity test covers new keys
specs/015-clinic-breadcrumbs/
  spec.md, plan.md, tasks.md   copied from .opencode/plan drafts
README.md               MOD   (optional) describe the trail instead of "Back to clinic" if mentioned
```

## Design

**One helper, one component.** `trail_for(pathname, local_name, locale)` is a pure function returning `[{ label, to }]`; `Breadcrumbs` maps it to a `<nav aria-label>` → `<ol>` with `aria-hidden` separators. Every crumb except the last is a `Link` (or `<a data-discover="false">`); the last is plain text.

Trail derivation from the route:
- `/clinic/:url_name/workers` → `Clinic(/clinic) › <local_name> › Workers`
- `.../rooms` → `Clinic › <local_name> › Rooms`
- `.../patients` → `Clinic › <local_name> › Patients`
- `.../appointments` → `Clinic › <local_name> › Appointments`
- `.../rooms/:room_id` → `Clinic › <local_name> › Rooms(/clinic/:url_name/rooms) › <room_name>`
- `/clinic` → no trail (component returns `null`)

`local_name` and `room_name` come from the view's existing loaded data; if unavailable, fall back to the `:url_name` slug / omit the room name. No new request.

**Local crumb target**: link back to the local's clinic context (`/clinic/:url_name/...` landing). Since there is no dedicated local-landing route, the simplest correct target is the local's section currently in view — i.e. the local crumb equals the section's own route. Choose the least surprising target during implementation and record it in `tasks.md`; it must not be a dead link.

**`Care` crumb**: intentionally omitted (header already shows the title). `/` is not linked from the trail.

**Back-link removal**: `link.back_to_clinic` / `link.back_to_rooms` disappear from three views; `link.back_to_appointments` was already unused. Keeping unused catalog keys is harmless, but if removed, remove from both catalogs together to preserve parity.

## Privacy Controls Design

No clinical data enters the trail. Crumbs are built from the current pathname, `url_name` (business slug), local name and room name. No fetch, no storage, no analytics. React escapes all interpolated text. Existing audit behaviour of the underlying views is unchanged.

## i18n Points

New keys in both en/es catalogs: `breadcrumb.clinic`, `breadcrumb.label` (landmark aria-label), and section crumbs can reuse existing `configure.workers`, `configure.rooms`, `placeholder.patients`, `section.appointments`. A `breadcrumb.separator` is decorative and needs no translated text. Extend `helpers.test.mjs` with `trail_for` cases asserting crumb order and last-crumb non-link behaviour; the existing key-parity test automatically covers new keys.

## Complexity Tracking

No constitution violation taken.
