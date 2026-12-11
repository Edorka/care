import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import BarcodeScanner from "./BarcodeScanner.jsx";
import { authenticated_get, authenticated_post, clear_tokens, use_locale } from "./App.jsx";
import { t } from "./messages.js";

const CATEGORIES = ["consumable", "instrument", "equipment", "material", "medicament"];
const UNITS = ["ml", "l", "pills", "unit"];

const EMPTY = {
  gtin: "", lot: "", category: "consumable", production_date: "", due_date: "",
  reception_date: "", max_units: "1", unit: "unit",
};

function display_date(value, locale) {
  return value ? new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date(value)) : "—";
}

export default function ResourcesView() {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [resources, setResources] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [show_form, setShowForm] = useState(false);
  const [status, setStatus] = useState(null);

  const base = `/clinic/locals/${encodeURIComponent(url_name)}`;

  const load = useCallback(async () => {
    try {
      const response = await authenticated_get(`${base}/resources`, locale);
      if (response.status === 401) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (!response.ok) throw new Error("request failed");
      setResources(await response.json());
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }, [base, locale, navigate]);

  useEffect(() => { load(); }, [load]);

  function change(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function decode(raw) {
    try {
      const response = await authenticated_post(`${base}/resources/scan`, locale, { raw });
      if (response.ok) {
        const parsed = await response.json();
        setForm((current) => ({
          ...current,
          gtin: parsed.gtin,
          lot: parsed.lot,
          production_date: parsed.production_date ?? "",
          due_date: parsed.due_date ?? "",
        }));
        setStatus(null);
      } else {
        setStatus({ kind: "error", text: t(locale, "invalid_gs1") });
      }
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  async function submit(event) {
    event.preventDefault();
    const body = {
      gtin: form.gtin, lot: form.lot, category: form.category,
      production_date: form.production_date || null,
      due_date: form.due_date || null,
      reception_date: form.reception_date,
      max_units: Number(form.max_units),
      unit: form.unit,
    };
    try {
      const response = await authenticated_post(`${base}/resources`, locale, body);
      if (!response.ok) {
        const error = await response.json();
        setStatus({ kind: "error", text: t(locale, error.message_id ?? "status.generic_error") });
        return;
      }
      setForm(EMPTY);
      setShowForm(false);
      setStatus(null);
      load();
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  return (
    <>
      <h2>{t(locale, "section.resources")}</h2>
      <button type="button" className="receive-resource" onClick={() => setShowForm(!show_form)}>
        {t(locale, "action.receive_resource")}
      </button>
      {status && <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">{status.text}</p>}
      {show_form && (
        <form className="create-form" onSubmit={submit}>
          <BarcodeScanner locale={locale} on_decode={decode} />
          {"gtin lot category production_date due_date reception_date max_units unit".split(" ").map((key) => (
            <label key={key} htmlFor={key}>
              <span>{t(locale, `field.${key}`)}</span>
              {key === "category" ? (
                <select id={key} name={key} value={form[key]} onChange={change}>
                  {CATEGORIES.map((category) => <option key={category} value={category}>{t(locale, `category.${category}`)}</option>)}
                </select>
              ) : key === "unit" ? (
                <select id={key} name={key} value={form[key]} onChange={change}>
                  {UNITS.map((unit) => <option key={unit} value={unit}>{t(locale, `unit.${unit}`)}</option>)}
                </select>
              ) : (
                <input
                  id={key} name={key}
                  type={["production_date", "due_date", "reception_date"].includes(key) ? "date" : key === "max_units" ? "number" : "text"}
                  min={key === "max_units" ? "1" : undefined}
                  value={form[key]} onChange={change}
                  required={["gtin", "lot", "reception_date", "max_units"].includes(key)}
                />
              )}
            </label>
          ))}
          <button type="submit">{t(locale, "action.receive_resource")}</button>
        </form>
      )}
      {resources.length === 0 ? (
        <p className="empty-state" role="status">{t(locale, "placeholder.empty")}</p>
      ) : (
        <table className="resources-table">
          <thead>
            <tr>
              <th>{t(locale, "field.category")}</th>
              <th>{t(locale, "field.gtin")}</th>
              <th>{t(locale, "field.lot")}</th>
              <th>{t(locale, "field.production_date")}</th>
              <th>{t(locale, "field.due_date")}</th>
              <th>{t(locale, "field.max_units")}</th>
              <th>{t(locale, "field.units_left")}</th>
            </tr>
          </thead>
          <tbody>
            {resources.map((resource) => (
              <tr key={resource.id}>
                <td>{t(locale, `category.${resource.category}`)}</td>
                <td>{resource.gtin}</td>
                <td>{resource.lot}</td>
                <td>{display_date(resource.production_date, locale)}</td>
                <td>{display_date(resource.due_date, locale)}</td>
                <td>{resource.max_units} {t(locale, `unit.${resource.unit}`)}</td>
                <td>{resource.units_left}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
