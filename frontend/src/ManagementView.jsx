import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Link, authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import CreateForm, { CREATE_FORMS } from "./CreateForm.jsx";
import { t } from "./messages.js";

const SECTION_KEYS = {
  workers: "placeholder.workers",
  rooms: "placeholder.rooms",
  patients: "placeholder.patients",
};

function item_label(locale, section, item) {
  if (section === "workers") return { main: item.name, meta: t(locale, `specialty.${item.specialty}`) };
  if (section === "patients") {
    const formatted = new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(new Date(item.created_at));
    return { main: item.clinical_record_number, meta: formatted };
  }
  return { main: item.code, meta: item.name };
}

export default function ManagementView({ section }) {
  const { locale } = use_locale();
  const { url_name } = useParams();
  const navigate = useNavigate();
  const [items, setItems] = useState(null);
  const [status, setStatus] = useState(null);

  const load_items = useCallback(async () => {
    try {
      const response = await authenticated_get(
        `/clinic/locals/${encodeURIComponent(url_name)}/${section}`,
        locale,
      );
      if (response.status === 401) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (!response.ok) throw new Error("request failed");
      setItems(await response.json());
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }, [section, url_name, locale, navigate]);

  useEffect(() => {
    setItems(null);
    setStatus(null);
    load_items();
  }, [load_items]);

  return (
    <>
      <h2>{t(locale, SECTION_KEYS[section])}</h2>
      <Link locale={locale} to="/clinic" id="link.back_to_clinic" />
      {section in CREATE_FORMS && (
        <CreateForm
          section={section}
          url_name={url_name}
          locale={locale}
          on_created={load_items}
          on_status={setStatus}
        />
      )}
      {status && (
        <p className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
          {status.text ?? status.content}
        </p>
      )}
      {items && items.length === 0 && (
        <p className="empty-state" role="status">{t(locale, "placeholder.empty")}</p>
      )}
      {items && items.length > 0 && (
        <ul className="item-list">
          {items.map((item) => {
            const label = item_label(locale, section, item);
            return (
              <li key={item.id}>
                <span>{label.main}</span>
                <span className="item-meta">{label.meta}</span>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}
