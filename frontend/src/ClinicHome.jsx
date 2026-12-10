import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import LocalPanel from "./LocalPanel.jsx";
import { authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import { t } from "./messages.js";

export default function ClinicHome() {
  const { locale } = use_locale();
  const navigate = useNavigate();
  const [locals, setLocals] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    authenticated_get("/clinic/locals", locale)
      .then(async (response) => {
        if (response.status === 401) {
          clear_tokens();
          navigate("/login", { replace: true, state: { expired: true } });
          return;
        }
        if (!response.ok) throw new Error("request failed");
        return response.json();
      })
      .then((data) => {
        if (active && data) setLocals(data);
      })
      .catch(() => {
        if (active) setError(t(locale, "status.generic_error"));
      });
    return () => { active = false; };
  }, [locale]);

  return (
    <>
      <h2>{t(locale, "clinic.locals")}</h2>
      {error && <p className="status error" role="status">{error}</p>}
      {locals && locals.length === 0 && <p className="empty-state" role="status">{t(locale, "status.no_locals")}</p>}
      {locals && locals.length > 0 && (
        <div className="panels">
          {locals.map((local, index) => (
            <LocalPanel key={local.id} locale={locale} local={local} expanded_by_default={index === 0} />
          ))}
        </div>
      )}
    </>
  );
}
