import { t } from "./messages.js";

export function row_label(locale, section, item) {
  if (section === "patients") return { main: item.clinical_record_number, meta: "" };
  if (section === "workers") return { main: item.name, meta: t(locale, `specialty.${item.specialty}`) };
  return { main: item.code, meta: item.name };
}
