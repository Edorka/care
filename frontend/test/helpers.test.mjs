import assert from "node:assert/strict";
import test from "node:test";

import { trail_for } from "../src/breadcrumb_trail.js";
import { CATALOGS, LOCALES, locale_options, t } from "../src/messages.js";
import { row_label } from "../src/patient_row_label.js";
import { group_by_room, is_due, search_patients, shift_day, utc_day } from "../src/patients_view_helpers.js";

test("en and es catalogs have identical keys", () => {
  assert.deepEqual(Object.keys(CATALOGS.en).sort(), Object.keys(CATALOGS.es).sort());
});

test("every region option resolves to an existing text catalog", () => {
  for (const [key, descriptor] of Object.entries(LOCALES)) {
    assert.ok(Object.hasOwn(CATALOGS, descriptor.text), `${key} points at a missing catalog`);
    assert.ok(CATALOGS[descriptor.text][descriptor.label], `${key} has no label`);
  }
  assert.deepEqual(locale_options(), ["en-US", "en-GB", "es-ES"]);
});

test("every catalog value is a non-empty string", () => {
  for (const [locale, catalog] of Object.entries(CATALOGS)) {
    for (const [key, value] of Object.entries(catalog)) {
      assert.equal(typeof value, "string", `${locale}.${key} must be a string`);
      assert.ok(value.length > 0, `${locale}.${key} must not be empty`);
    }
  }
});

test("t resolves text through the region descriptor", () => {
  assert.equal(t("en-US", "action.patients"), "Patients");
  assert.equal(t("en-GB", "action.patients"), "Patients");
  assert.equal(t("es-ES", "action.patients"), "Pacientes");
});

test("en-US and en-GB produce different date ordering", () => {
  const date = new Date("2026-12-09T12:00:00Z");
  const us = new Intl.DateTimeFormat("en-US", { dateStyle: "full" }).format(date);
  const gb = new Intl.DateTimeFormat("en-GB", { dateStyle: "full" }).format(date);
  assert.equal(us, "Wednesday, December 9, 2026");
  assert.equal(gb, "Wednesday, 9 December 2026");
  assert.notEqual(new Intl.DateTimeFormat("en-US", { dateStyle: "short" }).format(date), new Intl.DateTimeFormat("en-GB", { dateStyle: "short" }).format(date));
});

test("es-ES date is locale-aware", () => {
  const date = new Date("2026-12-09T12:00:00Z");
  assert.match(new Intl.DateTimeFormat("es-ES", { dateStyle: "full" }).format(date), /diciembre/i);
});

test("appointment trail is Clinic, local then section with only Clinic linked", () => {
  const trail = trail_for("/clinic/centro/appointments", "en-US", "Centro");
  assert.deepEqual(trail, [
    { label: "Clinic", to: "/clinic" },
    { label: "Centro", to: null },
    { label: "Appointments", to: null },
  ]);
});

test("room detail trail links Rooms one level up", () => {
  const trail = trail_for("/clinic/centro/rooms/42", "es-ES", "Centro");
  assert.deepEqual(trail, [
    { label: "Clínica", to: "/clinic" },
    { label: "Centro", to: null },
    { label: "Salas", to: "/clinic/centro/rooms" },
    { label: "42", to: null },
  ]);
});

test("patients trail ends with Patients, not Today's agenda", () => {
  const trail = trail_for("/clinic/centro/patients", "en-US", "Centro");
  assert.equal(trail[2].label, "Patients");
});

test("clinic home has no trail", () => {
  assert.deepEqual(trail_for("/clinic", "en-US"), []);
  assert.deepEqual(trail_for("/login", "en-US"), []);
});

test("patients title is Patients, not Today's agenda", () => {
  assert.equal(t("en-US", "placeholder.patients"), "Patients");
  assert.equal(t("es-ES", "placeholder.patients"), "Pacientes");
});

test("search_patients falls back to today's list when query is empty", () => {
  const all = [{ clinical_record_number: "DEMO-001" }, { clinical_record_number: "DEMO-002" }];
  const today = [all[1]];
  assert.deepEqual(search_patients(all, "  ", today), today);
});

test("search_patients matches all patients case-insensitively and ignores today filter", () => {
  const all = [
    { clinical_record_number: "DEMO-001" },
    { clinical_record_number: "demo-002" },
    { clinical_record_number: "OTHER-003" },
  ];
  const today = [all[2]];
  assert.deepEqual(search_patients(all, "DEMO-0", today), [all[0], all[1]]);
  assert.deepEqual(search_patients(all, "other", today), [all[2]]);
  assert.deepEqual(search_patients(all, "missing", today), []);
});

test("utc_day and shift_day roll over months and years", () => {
  assert.equal(utc_day(new Date("2026-12-31T23:30:00Z")), "2026-12-31");
  assert.equal(shift_day("2026-12-31", 1), "2027-01-01");
  assert.equal(shift_day("2027-01-01", -1), "2026-12-31");
  assert.equal(shift_day("2026-03-01", -1), "2026-02-28");
});

test("group_by_room groups by room, sorts by time and puts unknown rooms last", () => {
  const rooms = [{ id: "r1", name: "Sala 1" }, { id: "r2", name: "Sala 2" }];
  const appointments = [
    { id: "a2", room_id: "r1", starts_at: "2026-12-14T10:00:00Z" },
    { id: "a3", room_id: "gone", starts_at: "2026-12-14T09:00:00Z" },
    { id: "a1", room_id: "r1", starts_at: "2026-12-14T09:00:00Z" },
    { id: "a4", room_id: "r2", starts_at: "2026-12-14T11:00:00Z" },
  ];
  const groups = group_by_room(appointments, rooms, "Other");
  assert.equal(groups.length, 3);
  assert.deepEqual(groups[0].items.map((item) => item.id), ["a1", "a2"]);
  assert.deepEqual(groups[1].items.map((item) => item.id), ["a4"]);
  assert.deepEqual(groups[2], { room: { id: null, name: "Other" }, items: [appointments[1]] });
});

test("group_by_room returns no groups for an empty day", () => {
  assert.deepEqual(group_by_room([], [{ id: "r1", name: "Sala 1" }], "Other"), []);
});

test("row_label shows clinical_record_number for patients, not undefined code/name", () => {
  const patient = { id: "p1", clinical_record_number: "DEMO-001", created_at: "2026-12-14T09:00:00Z" };
  assert.deepEqual(row_label("en-US", "patients", patient), { main: "DEMO-001", meta: "" });
  assert.ok(!(JSON.stringify(row_label("en-US", "patients", patient)).includes("undefined")));
});

test("row_label keeps worker and room labels", () => {
  const worker = { name: "Dentista", specialty: "dentist" };
  const room = { code: "SALA-1", name: "Sala 1" };
  assert.deepEqual(row_label("en-US", "workers", worker), { main: "Dentista", meta: "Dentist" });
  assert.deepEqual(row_label("es-ES", "rooms", room), { main: "SALA-1", meta: "Sala 1" });
});

test("all new keys resolve in both catalogs", () => {
  for (const key of ["action.agenda", "action.prev_day", "action.next_day", "placeholder.no_matching_patients", "placeholder.unknown_room", "action.clear_search"]) {
    assert.ok(t("en-US", key), `en-US ${key}`);
    assert.ok(t("es-ES", key), `es-ES ${key}`);
  }
});

test("is_due is true from the start time onwards and false before it", () => {
  const now = new Date("2026-12-14T09:00:00Z");
  assert.equal(is_due("2026-12-14T09:00:00+00:00", now), true);
  assert.equal(is_due("2026-12-14T08:59:00+00:00", now), true);
  assert.equal(is_due("2026-12-14T09:01:00+00:00", now), false);
  assert.equal(is_due("2026-12-15T09:00:00+00:00", now), false);
});
