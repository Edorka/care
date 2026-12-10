# Feature Specification: Clinic Breadcrumbs

**Feature Branch**: `015-clinic-breadcrumbs`
**Created**: 2026-12-10
**Status**: Draft
**Input**: Replace the flat "Back to clinic" links on clinic sub-views with a browseable breadcrumb trail rendered in the top header bar where the `h1` used to be. The trail shows the hierarchy `Clinic › <location> › <section>`; "Care" is omitted because the trail itself now carries the app context. Ancestor crumbs are links; the current page crumb is plain text.

## User Stories

### User Story 1 – A visible, browseable location trail (Priority: P1)

Every protected clinic sub-view renders a breadcrumb trail that tells the user where they are and lets them jump back up one or more levels.

**Why this priority**: the existing "Back to clinic" link jumps several levels in one step and hides which location and section are selected; the trail makes both explicit.

**Independent Test**: on `/clinic/centro/appointments` the trail reads `Clinic › Centro › Appointments`; clicking `Clinic` returns to `/clinic`, clicking `Centro` returns to the local's appointment landing, and `Appointments` is non-interactive text.

**Acceptance Scenarios**:

1. **Given** a session and `/clinic`, **Then** no breadcrumb renders (the user is already at the top clinic level).
2. **Given** `/clinic/centro/appointments`, **Then** the trail renders `Clinic › Centro › Appointments` in that order.
3. **Given** that trail, **Then** `Clinic` is an anchor to `/clinic`, `Centro` is a link back to the local's clinic context, and `Appointments` is text, not a link.
4. **Given** the trail on any sub-view, **Then** it is the only navigation-up control; the old `link.back_to_clinic` / `link.back_to_rooms` links are gone from these views.
5. **Given** the `url_name` of a local, **Then** the middle crumb shows the local's name (not its slug, id or any patient value).

### User Story 2 – Trails for every child view (Priority: P1)

Workers, rooms, patients, appointments and the room detail view all show the same trail component with the correct last crumb.

**Why this priority**: consistency is what makes the hierarchy learnable; a single view without a trail breaks the mental model.

**Independent Test**: the five child routes render `Clinic › <local> › <section>` with section labels Workers / Rooms / Patients / Appointments / Rooms › <room id>.

**Acceptance Scenarios**:

1. **Given** `/clinic/centro/workers`, `/rooms`, `/patients` or `/appointments`, **Then** the last crumb matches the section's catalogued label.
2. **Given** `/clinic/centro/rooms/<room_id>`, **Then** the trail reads `Clinic › Centro › Rooms › <room id>` and `Rooms` links to `/clinic/centro/rooms`.
3. **Given** any child view, **Then** the trail is rendered in the shared `Shell` header in place of the `h1`; on `/clinic` (no trail) the `h1` title is shown instead.

### User Story 3 – Accessible and localized (Priority: P2)

The trail is announced as a navigation landmark, separators are decorative, and every label resolves from the en/es catalogs.

**Why this priority**: accessibility and i18n are constitution requirements and cheap to get right at construction time.

**Independent Test**: a `<nav aria-label="breadcrumb">` wraps an ordered list; separators are `aria-hidden`; both catalogs carry all keys and `node --test` key parity passes.

**Acceptance Scenarios**:

1. **Given** the trail, **Then** it is a `<nav>` landmark with a catalogued `aria-label` and crumbs are an `<ol>`.
2. **Given** a separator, **Then** it is `aria-hidden="true"` and not announced as content.
3. **Given** any visible crumb text, **Then** it resolves via `t(locale, key)` from the catalogs.
4. **Given** a locale switch, **Then** all crumb labels update in the same render (they read `use_locale()`).

## Edge Cases

- `/clinic` itself: no trail; rendering one would add a redundant "Clinic › Clinic".
- A local renaming changes its name on the next `ClinicHome` mount; the trail shows whatever name the view already has from its route context. No new fetch is introduced solely for the breadcrumb.
- An unknown path redirects to `/` via the existing catch-all; no trail is rendered there.
- Unknown or malformed `:url_name` values render as plain text, never as an HTML attribute or script; React escapes all text.
- Links to `/clinic` from a child route keep `data-discover="false"` (React Router v7 otherwise intercepts the anchor and changes the URL without re-rendering the route tree — see specs 010/011 post-release fixes).

## Requirements

### Functional Requirements

- **FR-001**: System MUST render a breadcrumb trail on every protected route below `/clinic`.
- **FR-002**: The trail MUST start at `Clinic` linking to `/clinic`; a top-level `Care` crumb MUST NOT be added because the header already displays the app title.
- **FR-003**: For routes carrying `:url_name`, the trail MUST include a middle crumb showing the local's name, resolved from the view's existing data, sourced without a new request.
- **FR-004**: The trail MUST include one crumb per remaining pathname segment, each labelled from a catalogued message id (Workers, Rooms, Patients, Appointments, or the room id for room detail; the room's display name is not available in the header context, so the id from the pathname is used).
- **FR-005**: The last crumb MUST be plain text and MUST NOT be an anchor; all preceding crumbs MUST be anchors.
- **FR-006**: Anchors that target `/clinic` from a child route MUST carry `data-discover="false"`; the trail MUST reuse the project's `Link` helper or an equivalent that sets it.
- **FR-007**: The trail MUST be a single shared component used by `ManagementView`, `AppointmentsView` and `RoomView`; no per-view duplication of trail markup.
- **FR-008**: The `link.back_to_clinic` and `link.back_to_rooms` links MUST be removed from the three views; this spec supersedes spec 007 FR-016's "catalogued back link to `/clinic`".
- **FR-009**: The trail MUST be a `<nav>` landmark with a catalogued `aria-label`, containing an `<ol>` with separators marked `aria-hidden="true"`.
- **FR-010**: All visible text and the landmark label MUST resolve via `t(locale, key)` with keys added to both `en` and `es` catalogs; adding a text locale MUST require only a new catalog.
- **FR-011**: System MUST NOT add a dependency, MUST NOT change the backend or any URL shape, and MUST NOT expose patient identifiers in the trail.
- **FR-012**: `npm run build` MUST succeed and `node --test` MUST pass, including a new small test of the trail-building helper.

## Key Entities

- **Breadcrumbs**: shared component rendering `Clinic › <local> › <section>` as an accessible navigation landmark.
- **Trail helper**: pure function mapping the current route (`pathname` + local name) to an ordered list of `{ label, to }` crumbs, unit-testable with `node --test`.
- **Link**: existing helper in `App.jsx` whose `data-discover="false"` is preserved for `/clinic` hops.

## Privacy & Data Protection (MANDATORY — constitution principle I)

### Personal Data Inventory

| Data element | Category | Why needed (Art. 9 basis) |
|---|---|---|
| `ClinicLocal.name`, `url_name` | non-personal premises data | Label the middle breadcrumb with the location the user is viewing; outside GDPR material scope. |
| Room `name` | non-personal operational data | Label the last crumb on the room detail view; outside GDPR material scope. |
| Section names | static catalogued labels | Label the last crumb; no personal data. |

No patient record is read, displayed or referenced. No `clinical_record_number`, patient `id`, diagnosis, note or contact data appears in the trail.

### Processing Rules

- **Purpose & lawful basis**: Art. 6(1)(b) for premises/staff context; Art. 9 is not triggered — no clinical data is processed by this feature.
- **Retention**: no new data is stored. The trail is derived from the current route and in-memory view state.
- **Access & audit**: no new endpoint is called, so no new clinical reads and no new audit events. Existing view fetches and their audit behaviour are unchanged.
- **Erasure / portability impact**: unchanged. A deleted local disappears from `ClinicHome`; no cached copy survives in the breadcrumb.
- **Cross-feature exposure**: crumbs carry only `url_name` (a business slug) and premises/room labels; no patient value appears in a URL, log, error, analytics payload or DOM beyond what the view already renders. Labels come from stable catalog keys; error bodies are never echoed.
- **Encryption**: unchanged; in transit via HTTPS in production.

## Success Criteria (technology-agnostic, measurable)

- **SC-001**: Each protected sub-view shows `Clinic › <local> › <section>`; `Clinic` and the local are anchors, the last crumb is text.
- **SC-002**: Clicking `Clinic` reliably returns to `/clinic` and renders the clinic home (no URL-only navigation regression).
- **SC-003**: The room detail view shows the extra `Rooms › <room id>` levels with `Rooms` linking one level up.
- **SC-004**: The trail is a labelled `<nav>` landmark with `aria-hidden` separators.
- **SC-005**: Every crumb label resolves in both en and es; key parity passes; locale switching updates trails in one render.
- **SC-006**: No `link.back_to_clinic` / `link.back_to_rooms` remains on the affected views; no patient identifier appears in any trail.
- **SC-007**: `npm run build` and `node --test` pass; no new dependency or backend change.

## Assumptions

- The local name is available in each view's existing data (or as the `url_name` slug when it is not); no new fetch is introduced only to label a breadcrumb.
- `data-discover="false"` remains necessary for any anchor to `/clinic` from a child route; this is a known React Router v7 behaviour documented in specs 010/011.
- "Care" is intentionally omitted from the trail; the breadcrumb trail now occupies the header where `h1` used to be, so a separate "Care" title would be redundant. On `/clinic` (no trail) the `app.title.clinic` `h1` is shown as a fallback.
- The dead `.back-link` CSS rule in `styles.css` may be removed as part of this change; no component uses it.
- Specs are drafted in `.opencode/plan/` during Plan mode and copied to `specs/015-clinic-breadcrumbs/` at implementation time, per the session's Plan-mode constraint.
