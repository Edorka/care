import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Link, authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import AgendaPanel from "./AgendaPanel.jsx";
import CreateForm from "./CreateForm.jsx";
import { t } from "./messages.js";

const SOURCE_ENDPOINTS = ["patients", "procedure-types", "workers", "rooms"];

export default function AppointmentsView() {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [sources, setSources] = useState({});
  const [status, setStatus] = useState(null);
  const [reload, setReload] = useState(0);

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
      setSources(Object.fromEntries(SOURCE_ENDPOINTS.map((endpoint, index) => [endpoint, bodies[index]])));
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.load_failed") });
    }
  }, [base, locale, navigate]);

  useEffect(() => { load_sources(); }, [load_sources]);

  const on_created = useCallback(() => setReload((value) => value + 1), []);

  return (
    <>
      <h2>{t(locale, "section.appointments")}</h2>
      <Link locale={locale} to="/clinic" id="link.back_to_clinic" />
      <CreateForm
        section="appointments"
        url_name={url_name}
        locale={locale}
        sources={sources}
        on_created={on_created}
        on_status={setStatus}
      />
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
      <AgendaPanel key={reload} locale={locale} url_name={url_name} />
    </>
  );
}
