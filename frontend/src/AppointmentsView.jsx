import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  authenticated_delete,
  authenticated_get,
  authenticated_post,
  clear_tokens,
  use_locale,
} from "./App.jsx";
import AppointmentForm from "./AppointmentForm.jsx";
import Icon from "./Icon.jsx";
import Modal from "./Modal.jsx";
import { t } from "./messages.js";
import { group_by_room, is_due, shift_day, utc_day } from "./patients_view_helpers.js";

const SOURCE_ENDPOINTS = ["patients", "procedure-types", "workers", "rooms", "resources"];

function label_for(items, id, field = "name") {
  return items.find((item) => item.id === id)?.[field] ?? "";
}

export default function AppointmentsView() {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [sources, setSources] = useState({});
  const [appointments, setAppointments] = useState([]);
  const [day, setDay] = useState(() => utc_day(new Date()));
  const day_ref = useRef(day);
  const [status, setStatus] = useState(null);
  const [modal, setModal] = useState(null);
  const [usage, setUsage] = useState(null);
  const [now, setNow] = useState(() => new Date());

  const base = `/clinic/locals/${encodeURIComponent(url_name)}`;

  const load_sources = useCallback(async () => {
    try {
      const responses = await Promise.all(SOURCE_ENDPOINTS.map((endpoint) => authenticated_get(`${base}/${endpoint}`, locale)));
      if (responses.some((response) => response.status === 401)) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (responses.some((response) => !response.ok)) throw new Error("request failed");
      const bodies = await Promise.all(responses.map((response) => response.json()));
      const rooms = bodies[SOURCE_ENDPOINTS.indexOf("rooms")];
      const enriched_rooms = await Promise.all(rooms.map(async (room) => {
        const response = await authenticated_get(`${base}/rooms/${room.id}/capabilities`, locale);
        if (!response.ok) return { ...room, capable_procedure_ids: [] };
        const body = await response.json();
        return { ...room, capable_procedure_ids: body.procedure_type_ids };
      }));
      const by_endpoint = Object.fromEntries(SOURCE_ENDPOINTS.map((endpoint, index) => [endpoint, bodies[index]]));
      by_endpoint.rooms = enriched_rooms;
      setSources(by_endpoint);
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }, [base, locale, navigate]);

  const load_appointments = useCallback(async () => {
    setAppointments([]);
    try {
      const response = await authenticated_get(`${base}/appointments?date=${day}`, locale);
      if (!response.ok) throw new Error("request failed");
      const rows = await response.json();
      if (day_ref.current === day) setAppointments(rows);
    } catch {
      if (day_ref.current === day) setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }, [base, locale, day]);

  useEffect(() => { day_ref.current = day; }, [day]);
  useEffect(() => { load_sources(); }, [load_sources]);
  useEffect(() => { load_appointments(); }, [load_appointments]);
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 60000);
    return () => clearInterval(timer);
  }, []);

  async function remove(appointment) {
    if (!window.confirm(t(locale, "confirm.delete_appointment"))) return;
    try {
      const response = await authenticated_delete(`${base}/appointments/${appointment.id}`, locale);
      if (!response.ok) throw new Error("request failed");
      setAppointments((current) => current.filter((item) => item.id !== appointment.id));
      setStatus(null);
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  function on_saved() {
    setModal(null);
    load_appointments();
  }

  async function open_usage(appointment) {
    try {
      const response = await authenticated_get(`${base}/appointments/${appointment.id}/consumptions`, locale);
      if (!response.ok) throw new Error("request failed");
      const consumptions = await response.json();
      setUsage({
        appointment_id: appointment.id,
        items: consumptions.filter((item) => item.status === "locked").map((item) => ({ ...item, used: String(item.units) })),
      });
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }

  async function submit_usage(event) {
    event.preventDefault();
    try {
      for (const item of usage.items) {
        const response = await authenticated_post(
          `${base}/appointments/${usage.appointment_id}/consumptions/${item.id}/use`,
          locale, { units: Number(item.used) },
        );
        if (!response.ok) {
          const error = await response.json();
          setStatus({ kind: "error", text: t(locale, error.message_id ?? "status.generic_error") });
          return;
        }
      }
      setUsage(null);
      setStatus(null);
      load_appointments();
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  const time = (value) => new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
  const displayed_day = new Intl.DateTimeFormat(locale, { dateStyle: "full", timeZone: "UTC" }).format(new Date(`${day}T00:00:00Z`));
  const groups = group_by_room(appointments, sources.rooms ?? [], t(locale, "placeholder.unknown_room"));

  return (
    <>
      <h2>{t(locale, "section.appointments")}</h2>
      <div className="day-navigation">
        <button type="button" onClick={() => setDay((current) => shift_day(current, -1))} aria-label={t(locale, "action.prev_day")} title={t(locale, "action.prev_day")}>
          <span aria-hidden="true">‹</span>
        </button>
        <span aria-live="polite">{displayed_day}</span>
        <button type="button" onClick={() => setDay((current) => shift_day(current, 1))} aria-label={t(locale, "action.next_day")} title={t(locale, "action.next_day")}>
          <span aria-hidden="true">›</span>
        </button>
      </div>
      <button type="button" className="create-appointment" onClick={() => setModal({ mode: "create" })}>
        <Icon name="plus" />
        <span>{t(locale, "action.create_appointment")}</span>
      </button>
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
      {groups.length === 0 ? (
        <p className="empty-state" role="status">{t(locale, "placeholder.empty")}</p>
      ) : (
        groups.map((group) => (
          <section className="room-appointments" key={group.room.id ?? "unknown"}>
            <h3>{group.room.name}</h3>
            <table className="appointments-table">
              <thead>
                <tr>
                  <th>{t(locale, "table.time")}</th>
                  <th>{t(locale, "table.patient")}</th>
                  <th>{t(locale, "table.procedure")}</th>
                  <th>{t(locale, "table.worker")}</th>
                  <th>{t(locale, "table.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {group.items.map((appointment) => (
                  <tr key={appointment.id}>
                    <td>{time(appointment.starts_at)}</td>
                    <td>{label_for(sources.patients ?? [], appointment.patient_id, "clinical_record_number")}</td>
                    <td>{label_for(sources["procedure-types"] ?? [], appointment.procedure_type_id)}</td>
                    <td>{label_for(sources.workers ?? [], appointment.worker_id)}</td>
                    <td className="row-actions">
                      <a href="#" className="row-action" onClick={(event) => { event.preventDefault(); setModal({ mode: "edit", appointment }); }} aria-label={t(locale, "action.edit_appointment")} title={t(locale, "action.edit_appointment")}>
                        <Icon name="pencil" />
                      </a>
                      {is_due(appointment.starts_at, now) && (
                        <a href="#" className="row-action" onClick={(event) => { event.preventDefault(); open_usage(appointment); }} aria-label={t(locale, "action.register_consumption")} title={t(locale, "action.register_consumption")}>
                          <Icon name="box-cross" />
                        </a>
                      )}
                      <a href="#" className="row-action" onClick={(event) => { event.preventDefault(); remove(appointment); }} aria-label={t(locale, "action.delete_appointment")} title={t(locale, "action.delete_appointment")}>
                        <Icon name="trash" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        ))
      )}
      {modal && (
        <Modal locale={locale} title={t(locale, modal.mode === "create" ? "section.appointments" : "section.edit_appointment")} onClose={() => setModal(null)}>
          <AppointmentForm
            locale={locale}
            url_name={url_name}
            sources={sources}
            initial={modal.mode === "edit" ? modal.appointment : null}
            on_saved={on_saved}
            on_status={setStatus}
          />
        </Modal>
      )}
      {usage && (
        <Modal locale={locale} title={t(locale, "action.register_consumption")} onClose={() => setUsage(null)}>
          {usage.items.length === 0 ? (
            <p className="empty-state">{t(locale, "placeholder.empty")}</p>
          ) : (
            <form className="create-form" onSubmit={submit_usage}>
              {usage.items.map((item) => (
                <label key={item.id} htmlFor={`used-${item.id}`}>
                  <span>{label_for(sources.resources ?? [], item.resource_id)} ({item.units})</span>
                  <input
                    id={`used-${item.id}`} type="number" min="1" max={item.units}
                    value={item.used}
                    onChange={(event) => setUsage((current) => ({
                      ...current,
                      items: current.items.map((entry) => entry.id === item.id ? { ...entry, used: event.target.value } : entry),
                    }))}
                    required
                  />
                </label>
              ))}
              <button type="submit">{t(locale, "action.save_capabilities")}</button>
            </form>
          )}
        </Modal>
      )}
    </>
  );
}
