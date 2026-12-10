import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Field, authenticated_post, clear_tokens } from "./App.jsx";
import { t } from "./messages.js";

const SPECIALTIES = ["administrative", "auxiliar", "orthodontist", "dentist"];

export const CREATE_FORMS = {
  rooms: {
    endpoint: "rooms",
    action: "action.create_room",
    fields: [
      { id: "code", label: "field.code", type: "text" },
      { id: "name", label: "field.name", type: "text" },
    ],
  },
  patients: {
    endpoint: "patients",
    action: "action.create_patient",
    fields: [
      { id: "clinical_record_number", label: "field.clinical_record_number", type: "text" },
    ],
  },
  workers: {
    endpoint: "workers",
    action: "action.create_worker",
    fields: [
      { id: "name", label: "field.name", type: "text" },
      { id: "specialty", label: "field.specialty", type: "select", options: SPECIALTIES.map((value) => ({ value, label_key: `specialty.${value}` })) },
    ],
  },
  appointments: {
    endpoint: "appointments",
    action: "action.create_appointment",
    fields: [
      { id: "patient_id", label: "field.patient", type: "select", source: "patients" },
      { id: "procedure_type_id", label: "field.procedure", type: "select", source: "procedure-types" },
      { id: "starts_at", label: "field.starts_at", type: "datetime-local" },
      { id: "worker_id", label: "field.worker", type: "select", source: "workers" },
      { id: "room_id", label: "field.room", type: "select", source: "rooms" },
    ],
  },
};

function options_for(field, sources, fields) {
  if (field.options) return field.options;
  let items = sources[field.source] ?? [];
  if (field.source === "rooms" && fields?.procedure_type_id) {
    const capable = items.filter((item) => item.capable_procedure_ids.length === 0 || item.capable_procedure_ids.includes(fields.procedure_type_id));
    if (capable.length > 0) items = capable;
  }
  return items.map((item) => ({ value: item.id, label: field.source === "patients" ? item.clinical_record_number : item.name }));
}

function initial_fields(descriptor_fields, sources) {
  return Object.fromEntries(descriptor_fields.map((field) => [field.id, field.type === "select" ? (options_for(field, sources)[0]?.value ?? "") : ""]));
}

export default function CreateForm({ section, url_name, locale, on_created, on_status, sources = {} }) {
  const descriptor = CREATE_FORMS[section];
  const navigate = useNavigate();
  const [fields, setFields] = useState(() => initial_fields(descriptor.fields, sources));
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setFields((current) => {
      const next = { ...current };
      for (const field of descriptor.fields) {
        if (field.type !== "select") continue;
        const available = options_for(field, sources, next).map((option) => option.value);
        if (!available.includes(next[field.id])) next[field.id] = available[0] ?? "";
      }
      return next;
    });
  }, [descriptor, sources, fields.procedure_type_id]);

  function change_field(event) {
    setFields({ ...fields, [event.target.name]: event.target.value });
  }

  async function handle_submit(event) {
    event.preventDefault();
    setSubmitting(true);
    on_status(null);
    const body = { ...fields };
    if (descriptor.fields.some((field) => field.id === "starts_at")) {
      body.starts_at = new Date(fields.starts_at).toISOString();
    }
    const path = `/clinic/locals/${encodeURIComponent(url_name)}/${descriptor.endpoint}`;
    try {
      const response = await authenticated_post(path, locale, body);
      if (response.status === 401) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (!response.ok) {
        on_status({ kind: "error", text: t(locale, section === "appointments" && response.status === 409 ? "status.appointment_conflict" : "status.create_failed") });
        return;
      }
      setFields(initial_fields(descriptor.fields, sources));
      on_created?.();
      on_status({ kind: "success", content: t(locale, "status.created") });
    } catch {
      on_status({ kind: "error", text: t(locale, "status.create_failed") });
    } finally {
      setSubmitting(false);
    }
  }

  const ready = descriptor.fields.every((field) => field.type !== "select" || fields[field.id]);

  return (
    <form className="create-form" onSubmit={handle_submit} aria-busy={submitting}>
      {descriptor.fields.map((field) => (
        field.type === "select" ? (
          <label key={field.id} htmlFor={field.id}>
            <span>{t(locale, field.label)}</span>
            <select id={field.id} name={field.id} value={fields[field.id]} onChange={change_field}>
              {options_for(field, sources, fields).map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label_key ? t(locale, option.label_key) : option.label}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <Field
            key={field.id}
            locale={locale}
            id={field.id}
            label={field.label}
            type={field.type}
            value={fields[field.id]}
            onChange={change_field}
          />
        )
      ))}
      <button type="submit" disabled={submitting || !ready}>{t(locale, descriptor.action)}</button>
    </form>
  );
}
