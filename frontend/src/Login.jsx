import { useEffect, useState } from "react";

import {
  Field,
  Link,
  Shell,
  Status,
  api_url,
  restore_session,
  store_tokens,
  use_locale,
} from "./App.jsx";
import { t } from "./messages.js";

export default function Login() {
  const { locale, change_locale } = use_locale();
  const [fields, setFields] = useState({ email: "", password: "" });
  const [status, setStatus] = useState(null);

  useEffect(() => {
    restore_session(locale).then((result) => {
      if (result) setStatus(result);
    });
  }, []);

  function change_field(event) {
    setFields({ ...fields, [event.target.name]: event.target.value });
  }

  async function handle_submit(event) {
    event.preventDefault();
    setStatus({ kind: "submitting" });
    try {
      const response = await fetch(api_url("/login"), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept-Language": locale },
        body: JSON.stringify(fields),
      });
      const body = await response.json();
      if (!response.ok) {
        setStatus({ kind: "error", text: typeof body.detail === "string" ? body.detail : null });
        return;
      }
      store_tokens(body);
      setStatus({ kind: "success", content: t(locale, "status.login_success") });
      setFields({ email: "", password: "" });
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  return (
    <Shell locale={locale} change_locale={change_locale} view="login">
      <form onSubmit={handle_submit}>
        <Field locale={locale} id="email" label="field.email" type="email" value={fields.email} onChange={change_field} />
        <Field locale={locale} id="password" label="field.password" type="password" value={fields.password} onChange={change_field} />
        <button type="submit">{t(locale, "action.login")}</button>
      </form>
      <Link locale={locale} to="/register" id="link.to_register" />
      <Status locale={locale} status={status} />
    </Shell>
  );
}
