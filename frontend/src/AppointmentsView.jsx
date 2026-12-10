import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  Link,
  authenticated_delete,
  authenticated_get,
  clear_tokens,
  use_locale,
} from "./App.jsx";
import AppointmentForm from "./AppointmentForm.jsx";
import Icon from "./Icon.jsx";
import Modal from "./Modal.jsx";
import { t } from "./messages.js";

const SOURCE_ENDPOINTS = ["patients", "procedure-types", "workers", "rooms"];

function label_for(items, id, field = "name") {
  return items.find((item) => item.id === id)?.[field] ?? "";
}

export default function AppointmentsView() {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [sources, setSources] = useState({});
  const [appointments, setAppointments] = useState([]);
  const [status, setStatus] = useState(null);
  const [modal, setModal] = useState(null);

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
    try {
      const response = await authenticated_get(`${base}/appointments`, locale);
      if (!response.ok) throw new Error("request failed");
      setAppointments(await response.json());
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }, [base, locale]);

  useEffect(() => { load_sources(); }, [load_sources]);
  useEffect(() => { load_appointments(); }, [load_appointments]);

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

  const time = (value) => new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

  return (
    <>
      <h2>{t(locale, "section.appointments")}</h2>
      <Link locale={locale} to="/clinic" id="link.back_to_clinic" />
      <button type="button" className="create-appointment" onClick={() => setModal({ mode: "create" })}>
        <Icon name="plus" />
        <span>{t(locale, "action.create_appointment")}</span>
      </button>
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
      {appointments.length === 0 ? (
        <p className="empty-state" role="status">{t(locale, "placeholder.empty")}</p>
      ) : (
        <table className="appointments-table">
          <thead>
            <tr>
              <th>{t(locale, "table.time")}</th>
              <th>{t(locale, "table.patient")}</th>
              <th>{t(locale, "table.procedure")}</th>
              <th>{t(locale, "table.room")}</th>
              <th>{t(locale, "table.actions")}</th>
            </tr>
          </thead>
          <tbody>
            {appointments.map((appointment) => (
              <tr key={appointment.id}>
                <td>{time(appointment.starts_at)}</td>
                <td>{label_for(sources.patients ?? [], appointment.patient_id, "clinical_record_number")}</td>
                <td>{label_for(sources["procedure-types"] ?? [], appointment.procedure_type_id)}</td>
                <td>{label_for(sources.rooms ?? [], appointment.room_id)}</td>
                <td className="row-actions">
                  <a href="#" className="row-action" onClick={(event) => { event.preventDefault(); setModal({ mode: "edit", appointment }); }} aria-label={t(locale, "action.edit_appointment")} title={t(locale, "action.edit_appointment")}>
                    <Icon name="pencil" />
                  </a>
                  <a href="#" className="row-action" onClick={(event) => { event.preventDefault(); remove(appointment); }} aria-label={t(locale, "action.delete_appointment")} title={t(locale, "action.delete_appointment")}>
                    <Icon name="trash" />
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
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
    </>
  );
}
