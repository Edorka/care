import assert from "node:assert/strict";
import test from "node:test";

import { trail_for } from "../src/breadcrumb_trail.js";
import { CATALOGS, LOCALES, locale_options, t } from "../src/messages.js";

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
