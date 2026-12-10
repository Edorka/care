import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Link as BackLink, authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import AppointmentForm from "./AppointmentForm.jsx";
import { t } from "./messages.js";

const SOURCE_ENDPOINTS = ["patients", "procedure-types", "workers", "rooms"];

export default function AppointmentView() {
  const { locale } = use_locale();
  const { url_name, appointment_id } = useParams();
  const navigate = useNavigate();
  const [sources, setSources] = useState(null);
  const [appointment, setAppointment] = useState(null);
  const [status, setStatus] = useState(null);
  const base = `/clinic/locals/${encodeURIComponent(url_name)}`;

  useEffect(() => {
    let active = true;
    const requests = [
      ...SOURCE_ENDPOINTS.map((endpoint) => authenticated_get(`${base}/${endpoint}`, locale)),
      authenticated_get(`${base}/appointments/${appointment_id}`, locale),
    ];
    Promise.all(requests).then(async (responses) => {
      if (responses.some((response) => response.status === 401)) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (responses.some((response) => !response.ok)) throw new Error("request failed");
      const bodies = await Promise.all(responses.map((response) => response.json()));
      const rooms = bodies[SOURCE_ENDPOINTS.indexOf("rooms")];
      const enriched = await Promise.all(rooms.map(async (room) => {
        const response = await authenticated_get(`${base}/rooms/${room.id}/capabilities`, locale);
        if (!response.ok) return { ...room, capable_procedure_ids: [] };
        const body = await response.json();
        return { ...room, capable_procedure_ids: body.procedure_type_ids };
      }));
      if (!active) return;
      const by_endpoint = Object.fromEntries(SOURCE_ENDPOINTS.map((endpoint, index) => [endpoint, bodies[index]]));
      by_endpoint.rooms = enriched;
      setSources(by_endpoint);
      setAppointment(bodies[SOURCE_ENDPOINTS.length]);
    }).catch(() => { if (active) setStatus({ kind: "error", text: t(locale, "status.load_failed") }); });
    return () => { active = false; };
  }, [base, locale, navigate, appointment_id, appointment]);

  return (
    <>
      <h2>{t(locale, "section.edit_appointment")}</h2>
      <BackLink locale={locale} to={`/clinic/${encodeURIComponent(url_name)}/appointments`} id="link.back_to_appointments" />
      {status && <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">{status.text ?? status.content}</p>}
      {sources && appointment && (
        <AppointmentForm
          locale={locale}
          url_name={url_name}
          sources={sources}
          initial={appointment}

          on_status={setStatus}
        />
      )}
    </>
  );
}
