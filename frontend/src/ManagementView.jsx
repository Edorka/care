import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import CreateForm, { CREATE_FORMS } from "./CreateForm.jsx";
import Icon from "./Icon.jsx";
import { t } from "./messages.js";
import { row_label } from "./patient_row_label.js";
import { search_patients, utc_day } from "./patients_view_helpers.js";

const SECTION_KEYS = {
  workers: "placeholder.workers",
  rooms: "placeholder.rooms",
  patients: "placeholder.patients",
};

const SEARCH_DEBOUNCE_MS = 300;

export default function ManagementView({ section }) {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [items, setItems] = useState(null);
  const [today_ids, setTodayIds] = useState([]);
  const [query, setQuery] = useState("");
  const [debounced_query, setDebouncedQuery] = useState("");
  const [capability_counts, setCapabilityCounts] = useState({});
  const [status, setStatus] = useState(null);
  const search_ref = useRef(null);
  const base = `/clinic/locals/${encodeURIComponent(url_name)}`;

  const load_items = useCallback(async () => {
    try {
      const paths = [`${base}/${section}`];
      if (section === "patients") paths.push(`${base}/appointments?date=${utc_day(new Date())}`);
      const responses = await Promise.all(paths.map((path) => authenticated_get(path, locale)));
      if (responses.some((response) => response.status === 401)) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (responses.some((response) => !response.ok)) throw new Error("request failed");
      const [body, appointments] = await Promise.all(responses.map((response) => response.json()));
      setItems(body);
      if (section === "patients") setTodayIds([...new Set((appointments ?? []).map((item) => item.patient_id))]);
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }, [base, section, locale, navigate]);

  useEffect(() => {
    setItems(null);
    setStatus(null);
    setQuery("");
    setDebouncedQuery("");
    load_items();
  }, [load_items]);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query), SEARCH_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    if (section !== "rooms" || !items) return;
    Promise.all(items.map(async (room) => {
      const response = await authenticated_get(`${base}/rooms/${room.id}/capabilities`, locale);
      if (!response.ok) return [room.id, 0];
      const body = await response.json();
      return [room.id, body.procedure_type_ids.length];
    })).then((entries) => setCapabilityCounts(Object.fromEntries(entries))).catch(() => setCapabilityCounts({}));
  }, [section, base, locale, items]);

  function clear_search() {
    setQuery("");
    setDebouncedQuery("");
    search_ref.current?.focus();
  }

  const todays_patients = (items ?? []).filter((item) => today_ids.includes(item.id));
  const visible = section === "patients"
    ? search_patients(items ?? [], debounced_query, todays_patients)
    : items ?? [];

  return (
    <>
      <h2>{t(locale, SECTION_KEYS[section])}</h2>
      {section === "patients" && (
        <div className="patient-search">
          <input
            ref={search_ref}
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t(locale, "field.search_patients")}
            aria-label={t(locale, "field.search_patients")}
          />
          {query && (
            <button
              type="button"
              className="patient-search-clear"
              onClick={clear_search}
              aria-label={t(locale, "action.clear_search")}
              title={t(locale, "action.clear_search")}
            >
              <span aria-hidden="true">×</span>
            </button>
          )}
        </div>
      )}
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
      {items && visible.length === 0 && (
        <p className="empty-state" role="status">
          {t(locale, debounced_query ? "placeholder.no_matching_patients" : "placeholder.empty")}
        </p>
      )}
      {items && visible.length > 0 && section === "rooms" && (
        <ul className="item-list room-list">
          {visible.map((room) => (
            <li key={room.id}>
              <span className="room-name" title={room.name}>{room.name}</span>
              <span className="item-meta">{room.code}</span>
              <span className="room-count">{t(locale, "field.procedure_count")}: {capability_counts[room.id] ?? 0}</span>
              <a
                className="edit-link"
                href={`/clinic/${encodeURIComponent(url_name)}/rooms/${room.id}`}
                aria-label={t(locale, "action.edit_room")}
                title={t(locale, "action.edit_room")}
              >
                <Icon name="pencil" />
              </a>
            </li>
          ))}
        </ul>
      )}
      {items && visible.length > 0 && section !== "rooms" && (
        <ul className="item-list">
          {visible.map((item) => {
            const label = row_label(locale, section, item);
            return (
              <li key={item.id}>
                <span>{label.main}</span>
                <span className="item-meta">{label.meta}</span>
              </li>
            );
          })}
        </ul>
      )}
      {section in CREATE_FORMS && (
        <CreateForm
          section={section}
          url_name={url_name}
          locale={locale}
          on_created={load_items}
          on_status={setStatus}
        />
      )}
    </>
  );
}
