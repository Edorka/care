import { useEffect, useState } from "react";

import { authenticated_get, clear_tokens } from "./App.jsx";
import { t } from "./messages.js";

export function today_label(locale) {
  return new Intl.DateTimeFormat(locale, { dateStyle: "full" }).format(new Date());
}

function today_iso() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export function time_label(locale, value) {
  return new Intl.DateTimeFormat(locale, { timeStyle: "short" }).format(new Date(value));
}

export default function AgendaPanel({ locale, url_name }) {
  const [appointments, setAppointments] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    const day = today_iso();
    authenticated_get(`/clinic/locals/${encodeURIComponent(url_name)}/appointments?date=${day}`, locale)
      .then(async (response) => {
        if (response.status === 401) {
          clear_tokens();
          return null;
        }
        if (!response.ok) throw new Error("request failed");
        return response.json();
      })
      .then((data) => {
        if (!active || data === null) return;
        setAppointments(data);
        setFailed(false);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => { active = false; };
  }, [url_name, locale]);

  return (
    <section className="agenda" aria-label={t(locale, "clinic.today")}>
      <p className="agenda-date">{today_label(locale)}</p>
      {failed && <p className="status error" role="status">{t(locale, "status.load_failed")}</p>}
      {appointments && appointments.length === 0 && (
        <p className="empty-state" role="status">{t(locale, "placeholder.no_appointments")}</p>
      )}
      {appointments && appointments.length > 0 && (
        <ul className="item-list">
          {appointments.map((appointment) => (
            <li key={appointment.id}>
              <span>{time_label(locale, appointment.starts_at)}</span>
              <span className="item-meta">{appointment.duration_minutes} min</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
