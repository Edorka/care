import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import {
  Field,
  Link,
  Shell,
  Status,
  api_url,
  DemoNotice,
  restore_session,
  store_tokens,
  use_locale,
} from "./App.jsx";
import { t } from "./messages.js";

export default function Login() {
  const { locale, change_locale } = use_locale();
  const navigate = useNavigate();
  const location = useLocation();
  const [fields, setFields] = useState({ email: "", password: "" });
  const [status, setStatus] = useState(
    location.state?.expired ? { kind: "error", text: t(locale, "status.session_expired") } : null
  );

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
      navigate("/clinic", { replace: true });
    } catch {
      setStatus({ kind: "error", text: t(locale, "status.generic_error") });
    }
  }

  return (
    <Shell locale={locale} change_locale={change_locale} view="login" showNotice={false}>
      <form onSubmit={handle_submit}>
        <Field locale={locale} id="email" label="field.email" type="email" value={fields.email} onChange={change_field} />
        <Field locale={locale} id="password" label="field.password" type="password" value={fields.password} onChange={change_field} />
        <DemoNotice locale={locale} />
        <button type="submit">{t(locale, "action.login")}</button>
      </form>
      <Link locale={locale} to="/register" id="link.to_register" />
      <Status locale={locale} status={status} />
    </Shell>
  );
}
