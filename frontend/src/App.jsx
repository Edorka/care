import { createContext, useContext, useEffect, useState } from "react";

import Breadcrumbs from "./Breadcrumbs.jsx";
import Icon from "./Icon.jsx";
import { locale_options, persist_locale, resolve_locale, t } from "./messages.js";

const API_BASE = process.env.CARE_API_URL ?? "http://localhost:8000";
const REFRESH_KEY = "care.refresh_token";
let access_token = null;

export function api_url(path) {
  return `${API_BASE}${path}`;
}

export function Field({ locale, id, label, type = "text", value, onChange, describedBy }) {
  return (
    <label htmlFor={id}>
      <span>{t(locale, label)}</span>
      <input
        id={id}
        name={id}
        type={type}
        value={value}
        onChange={onChange}
        aria-describedby={describedBy}
        required
      />
    </label>
  );
}

export function DemoNotice({ locale, plain = false }) {
  return (
    <p className={plain ? "demo-notice" : "notice"}>
      <span>{t(locale, "demo.notice")}</span>{" "}
      <span>{t(locale, "link.visit_project")}</span>{" "}
      <a href="https://github.com/Edorka/care" target="_blank" rel="noopener noreferrer" aria-label={t(locale, "link.github")}>
        <Icon name="github" className="icon icon-github" />
      </a>
    </p>
  );
}

export function Shell({ locale, change_locale, view, wide = false, showNotice = true, children }) {
  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  return (
    <main className={wide ? "wide" : undefined}>
      <header>
        <div className="brand">
          <Icon name="tooth" className="icon icon-brand" />
          {view === "clinic"
            ? <Breadcrumbs locale={locale} fallback={t(locale, "app.title.clinic")} />
            : <h1>{t(locale, `app.title.${view}`)}</h1>}
        </div>
        <label htmlFor="locale">
          <span>{t(locale, "language.label")}</span>
          <select id="locale" value={locale} onChange={change_locale}>
            {locale_options().map((key) => (
              <option key={key} value={key}>{t(locale, `locale.${key.toLowerCase().replace("-", "_")}`)}</option>
            ))}
          </select>
        </label>
      </header>
      {children}
      {showNotice && <DemoNotice locale={locale} plain={wide} />}
    </main>
  );
}

const LocaleContext = createContext(null);

export function LocaleProvider({ children }) {
  const [locale, setLocale] = useState(resolve_locale);
  return (
    <LocaleContext.Provider value={{
      locale,
      change_locale(event) {
        const next = event.target.value;
        persist_locale(next);
        setLocale(next);
      },
    }}>
      {children}
    </LocaleContext.Provider>
  );
}

export function use_locale() {
  const value = useContext(LocaleContext);
  if (!value) throw new Error("use_locale requires LocaleProvider");
  return value;
}

export function Status({ locale, status }) {
  if (!status) return null;
  if (status.kind === "submitting") return <div className="status" role="status">{t(locale, "status.submitting")}</div>;
  return (
    <div className={`status ${status.kind === "error" ? "error" : ""}`} role="status">
      {status.kind === "error" ? status.text ?? t(locale, "status.generic_error") : status.content}
    </div>
  );
}

export function Link({ locale, to, id }) {
  return <p className="nav"><a href={to} data-discover="false">{t(locale, id)}</a></p>;
}

export function store_tokens(pair) {
  access_token = pair.access_token;
  try {
    localStorage.setItem(REFRESH_KEY, pair.refresh_token);
  } catch {
    return;
  }
}

export function stored_refresh_token() {
  try {
    return localStorage.getItem(REFRESH_KEY);
  } catch {
    return null;
  }
}

export function clear_tokens() {
  access_token = null;
  try {
    localStorage.removeItem(REFRESH_KEY);
  } catch {
    return;
  }
}

export function current_access_token() {
  return access_token;
}

export function authenticated_get(path, locale) {
  return fetch(api_url(path), {
    headers: {
      "Authorization": `Bearer ${access_token ?? ""}`,
      "Accept-Language": locale,
    },
  });
}

export function authenticated_post(path, locale, body) {
  return fetch(api_url(path), {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${access_token ?? ""}`,
      "Accept-Language": locale,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}

export function authenticated_put(path, locale, body) {
  return fetch(api_url(path), {
    method: "PUT",
    headers: {
      "Authorization": `Bearer ${access_token ?? ""}`,
      "Accept-Language": locale,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}

export function authenticated_patch(path, locale, body) {
  return fetch(api_url(path), {
    method: "PATCH",
    headers: {
      "Authorization": `Bearer ${access_token ?? ""}`,
      "Accept-Language": locale,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}

export function authenticated_delete(path, locale) {
  return fetch(api_url(path), {
    method: "DELETE",
    headers: {
      "Authorization": `Bearer ${access_token ?? ""}`,
      "Accept-Language": locale,
    },
  });
}

export async function restore_session(locale, attempts = 3) {
  const refresh_token = stored_refresh_token();
  if (!refresh_token) return null;
  try {
    const response = await fetch(api_url("/refresh"), {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept-Language": locale },
      body: JSON.stringify({ refresh_token }),
    });
    if (!response.ok) {
      if (attempts > 1) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        return restore_session(locale, attempts - 1);
      }
      return { kind: "error", text: t(locale, "status.refresh_failed") };
    }
    store_tokens(await response.json());
    return { kind: "success", content: t(locale, "status.session_restored") };
  } catch {
    return { kind: "error", text: t(locale, "status.generic_error") };
  }
}
