# Tasks: Clinic Breadcrumbs

**Branch**: `015-clinic-breadcrumbs` | **Spec**: spec.md | **Plan**: plan.md

## Implementation

- [x] T001 Copied `spec.md`, `plan.md`, `tasks.md` into `specs/015-clinic-breadcrumbs/`.
- [x] T002 Added `breadcrumb.clinic` / `breadcrumb.label` to en and es in `frontend/src/messages.js`; reused `configure.workers`, `configure.rooms`, `placeholder.patients`, `section.appointments`. Removed the now-unused `link.back_to_clinic`, `link.back_to_rooms`, `link.back_to_appointments` from both catalogs; key parity holds.
- [x] T003 Added `frontend/src/breadcrumb_trail.js` exporting pure `trail_for(pathname, locale, local_name)` and `frontend/src/Breadcrumbs.jsx` rendering `<nav aria-label>` → `<ol>` with `aria-hidden` separators. Last crumb is an `aria-current="page"` span; earlier crumbs are anchors with `data-discover="false"`. When the trail is empty (`/clinic`), it renders the `h1` title fallback. The helper lives in a separate `.js` file so `node --test` can import it without JSX or a router.
- [x] T004 Decision: the local crumb is **plain text** (not a link). There is no dedicated local-landing route, so a link would be dead or duplicate `Clinic`. `Rooms` on a room-detail page links to `/clinic/:url_name/rooms`. Local label falls back to the `url_name` slug because no view has the local's display name in its loaded data and adding a fetch would violate the spec. Room detail's last crumb uses the room id from the pathname: the trail now lives in `Shell`, which has no access to `RoomView`'s loaded room name.
- [x] T005 Removed the back link from `ManagementView.jsx` (workers/rooms/patients); trail now renders in `Shell` header.
- [x] T006 Removed the back link from `AppointmentsView.jsx`; removed the now-unused `Link` import.
- [x] T007 Removed the back link from `RoomView.jsx`; trail now renders in `Shell` header.
- [x] T007a Moved `<Breadcrumbs>` into `Shell` (`App.jsx`), replacing `<h1>` for `view="clinic"`; login/register keep their `h1`.
- [x] T008 Added `.breadcrumbs` rules to `styles.css` and removed the dead `.back-link` rule.
- [x] T009 Removed all three unused back-link catalog keys from both catalogs (verified no callers remained).
- [x] T010 Added three `trail_for` tests to `frontend/test/helpers.test.mjs`. `node --test`: 9/9 pass. `npm run build`: succeeds.
- [ ] T011 Manual browser check still pending: verify `Clinic` link returns to `/clinic` and renders the home (URL-only navigation regression), and that switching locale updates trail labels.
- [ ] T012 Skipped: `README.md` describes `/login`, `/register`, `/clinic` and the Appointments button but never mentions the old back link, so no change needed.

## Post-release notes

- `shortcut:` the local crumb is plain text showing the `url_name` slug, not a link to a local landing page; no such route exists and adding one is out of scope. Upgrade when a local home route is introduced.
- `shortcut:` no new fetch is introduced to obtain the local's display name; the slug is safe and human-readable (spec 006). Room detail's last crumb shows the room id because the trail lives in `Shell`, which cannot read `RoomView`'s loaded room name without new shared state.
- The `data-discover="false"` workaround must be preserved on the `Clinic` anchor; dropping it reintroduces the React Router v7 URL-only navigation bug from specs 010/011.

## Not done / risk

- No automated browser test harness exists in this repo (`node --test` covers helpers only); T011 is a manual check.
- Not re-verified in a live browser this session — build and unit tests only.
