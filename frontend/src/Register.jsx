import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { DemoNotice, Field, Link, Shell, Status, api_url, use_locale } from "./App.jsx";
import { t } from "./messages.js";

const INITIAL_FIELDS = {
  clinic_name: "",
  local_name: "",
  telephone: "",
  address: "",
  name: "",
  surname: "",
  email: "",
  password: "",
  password_confirmation: "",
};

const PASSWORD_RULES = [
  { key: "length", test: (value) => value.length >= 12 },
  { key: "uppercase", test: (value) => /[A-ZÁÉÍÓÚÑÜ]/.test(value) },
  { key: "digit", test: (value) => /[0-9]/.test(value) },
  { key: "symbol", test: (value) => /[^A-Za-z0-9ÁÉÍÓÚáéíóúñÑüÜ\s]/.test(value) },
];

function unmet_rules(password) {
  return PASSWORD_RULES.filter((rule) => !rule.test(password)).map((rule) => rule.key);
}

function build_payload(fields, brandColor) {
  return {
    clinic: { name: fields.clinic_name, brand_color: brandColor },
    owner: {
      name: fields.name,
      surname: fields.surname,
      email: fields.email,
      password: fields.password,
    },
    local: {
      name: fields.local_name,
      telephone: fields.telephone,
      address: fields.address.trim() || null,
    },
  };
}

async function submit_registration(fields, brandColor, locale) {
  const response = await fetch(api_url("/clinics/register"), {
    method: "POST",
    headers: { "Content-Type": "application/json", "Accept-Language": locale },
    body: JSON.stringify(build_payload(fields, brandColor)),
  });
  if (response.ok) return null;
  const body = await response.json();
  return typeof body.detail === "string" ? body.detail : null;
}

export default function Register() {
  const { locale, change_locale } = use_locale();
  const navigate = useNavigate();
  const [brandColor, setBrandColor] = useState("#0f8b8d");
  const [fields, setFields] = useState(INITIAL_FIELDS);
  const [status, setStatus] = useState(null);

  const pending = unmet_rules(fields.password);
  const password_touched = fields.password.length > 0;
  const mismatched = fields.password_confirmation.length > 0 && fields.password !== fields.password_confirmation;
  const canSubmit = pending.length === 0 && fields.password === fields.password_confirmation && status?.kind !== "submitting";

  useEffect(() => {
    document.documentElement.style.setProperty("--color-primary", brandColor);
  }, [brandColor]);

  function change_field(event) {
    setFields({ ...fields, [event.target.name]: event.target.value });
  }

  async function handle_submit(event) {
    event.preventDefault();
    if (!canSubmit) return;
    setStatus({ kind: "submitting" });
    try {
      const error = await submit_registration(fields, brandColor, locale);
      if (error === null) {
        navigate("/login", { replace: true });
        return;
      }
      setStatus({ kind: "error", text: error });
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  return (
    <Shell locale={locale} change_locale={change_locale} view="register" showNotice={false}>
      <form onSubmit={handle_submit}>
        <h2>{t(locale, "section.clinic")}</h2>
        <Field locale={locale} id="clinic_name" label="field.clinic_name" value={fields.clinic_name} onChange={change_field} />
        <label htmlFor="brand_color">
          <span>{t(locale, "field.brand_color")}</span>
          <input id="brand_color" name="brand_color" type="color" value={brandColor} onChange={(event) => setBrandColor(event.target.value)} />
        </label>

        <h2>{t(locale, "section.owner")}</h2>
        <Field locale={locale} id="name" label="field.name" value={fields.name} onChange={change_field} />
        <Field locale={locale} id="surname" label="field.surname" value={fields.surname} onChange={change_field} />
        <Field locale={locale} id="email" label="field.email" type="email" value={fields.email} onChange={change_field} />
        <Field locale={locale} id="password" label="field.password" type="password" value={fields.password} onChange={change_field} describedBy={password_touched ? "password-requirements" : undefined} />

        {password_touched && (
          <div className="requirements" id="password-requirements" aria-live="polite">
            <span className="requirements-label">{t(locale, "password.requirements.label")}</span>
            <ul>
              {PASSWORD_RULES.map((rule) => (
                <li key={rule.key} className={pending.includes(rule.key) ? "pending" : "met"}>
                  <span aria-hidden="true">{pending.includes(rule.key) ? "○" : "✓"}</span>{" "}
                  {t(locale, `password.rule.${rule.key}`)}
                </li>
              ))}
            </ul>
          </div>
        )}

        <Field locale={locale} id="password_confirmation" label="field.password_confirmation" type="password" value={fields.password_confirmation} onChange={change_field} describedBy={mismatched ? "password-mismatch" : undefined} />
        {mismatched && <p className="field-error" id="password-mismatch" role="alert">{t(locale, "password.mismatch")}</p>}

        <h2>{t(locale, "section.local")}</h2>
        <p className="note">{t(locale, "local.more_later")}</p>
        <Field locale={locale} id="local_name" label="field.local_name" value={fields.local_name} onChange={change_field} />
        <Field locale={locale} id="telephone" label="field.telephone" type="tel" value={fields.telephone} onChange={change_field} />
        <label htmlFor="address">
          <span>{t(locale, "field.address")}</span>
          <input id="address" name="address" type="text" maxLength="200" value={fields.address} onChange={change_field} />
        </label>

        <DemoNotice locale={locale} />
        <button type="submit" disabled={!canSubmit}>{t(locale, "action.register")}</button>
      </form>

      {status?.kind === "error" && (
        <div className="status error" role="status">
          {status.text ?? t(locale, "status.generic_error")}
        </div>
      )}
      {status?.kind === "submitting" && <div className="status" role="status">{t(locale, "status.submitting")}</div>}
      <Link locale={locale} to="/login" id="link.to_login" />
    </Shell>
  );
}
