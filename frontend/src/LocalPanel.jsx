import { useId, useState } from "react";
import { useNavigate } from "react-router-dom";

import ConfigureMenu from "./ConfigureMenu.jsx";
import Icon from "./Icon.jsx";
import { t } from "./messages.js";

export default function LocalPanel({ locale, local, expanded_by_default }) {
  const [expanded, setExpanded] = useState(expanded_by_default);
  const body_id = useId();
  const navigate = useNavigate();
  const base = `/clinic/${encodeURIComponent(local.url_name)}`;

  return (
    <section className={`panel ${expanded ? "expanded" : ""}`}>
      <div className="panel-header">
        <button
          type="button"
          className="panel-toggle"
          aria-expanded={expanded}
          aria-controls={body_id}
          onClick={() => setExpanded(!expanded)}
        >
          <span className="chevron" aria-hidden="true">{expanded ? "▾" : "▸"}</span>
          <span>{local.name}</span>
        </button>
        <ConfigureMenu locale={locale} url_name={local.url_name} />
      </div>
      {expanded && (
        <div className="panel-body" id={body_id}>
          <button
            type="button"
            className="patients-button"
            onClick={() => navigate(`${base}/patients`)}
          >
            <Icon name="person" />
            <span>{t(locale, "action.patients")}</span>
          </button>
          <button
            type="button"
            className="patients-button"
            onClick={() => navigate(`${base}/appointments`)}
          >
            <Icon name="calendar" />
            <span>{t(locale, "section.appointments")}</span>
          </button>
          <button
            type="button"
            className="patients-button"
            onClick={() => navigate(`${base}/resources`)}
          >
            <Icon name="rooms" />
            <span>{t(locale, "section.resources")}</span>
          </button>
        </div>
      )}
    </section>
  );
}
