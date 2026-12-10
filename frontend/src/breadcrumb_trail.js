import { t } from "./messages.js";

const SECTION_KEYS = {
  workers: "configure.workers",
  rooms: "configure.rooms",
  patients: "placeholder.patients",
  appointments: "section.appointments",
};

export function trail_for(pathname, locale, local_name) {
  const parts = pathname.split("/").filter(Boolean);
  if (parts[0] !== "clinic" || parts.length < 3) return [];
  const url_name = parts[1];
  const trail = [
    { label: t(locale, "breadcrumb.clinic"), to: "/clinic" },
    { label: local_name ?? url_name, to: null },
  ];
  const section = parts[2];
  if (section === "rooms" && parts.length >= 4) {
    trail.push({ label: t(locale, "configure.rooms"), to: `/clinic/${encodeURIComponent(url_name)}/rooms` });
    trail.push({ label: parts[3], to: null });
    return trail;
  }
  const key = SECTION_KEYS[section];
  if (key) trail.push({ label: t(locale, key), to: null });
  return trail;
}
