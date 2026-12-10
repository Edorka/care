import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Link, authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import AppointmentForm from "./AppointmentForm.jsx";
import { t } from "./messages.js";

const SOURCE_ENDPOINTS = ["patients", "procedure-types", "workers", "rooms"];

export default function AppointmentsView() {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [sources, setSources] = useState({});
  const [status, setStatus] = useState(null);
  const [saved, setSaved] = useState(null);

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

  useEffect(() => { load_sources(); }, [load_sources]);

  function on_saved(appointment) {
    setSaved(appointment);
  }

  return (
    <>
      <h2>{t(locale, "section.appointments")}</h2>
      <Link locale={locale} to="/clinic" id="link.back_to_clinic" />
      {saved && (
        <p className="status success" role="status">
          <a href={`/clinic/${encodeURIComponent(url_name)}/appointments/${saved.id}`}>{t(locale, "action.edit_appointment")}</a>
        </p>
      )}
      <AppointmentForm
        locale={locale}
        url_name={url_name}
        sources={sources}
        on_saved={on_saved}
        on_status={setStatus}
      />
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
    </>
  );
}
