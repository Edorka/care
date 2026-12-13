import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Field, authenticated_get, authenticated_patch, authenticated_post, clear_tokens } from "./App.jsx";
import Icon from "./Icon.jsx";
import { t } from "./messages.js";

const DEBOUNCE_MS = 1000;

function first_value(items) {
  return items[0]?.id ?? "";
}

function initial_state(sources, initial) {
  const patients = sources.patients ?? [];
  const procedures = sources["procedure-types"] ?? [];
  const workers = sources.workers ?? [];
  const rooms = sources.rooms ?? [];
  if (initial) {
    return {
      patient_id: initial.patient_id,
      procedure_type_id: initial.procedure_type_id,
      starts_at: to_local_input(initial.starts_at),
      worker_id: initial.worker_id,
      room_id: initial.room_id,
    };
  }
  return {
    patient_id: first_value(patients),
    procedure_type_id: first_value(procedures),
    starts_at: "",
    worker_id: first_value(workers),
    room_id: first_value(rooms),
  };
}

function to_local_input(value) {
  if (!value) return "";
  const date = new Date(value);
  const pad = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function date_part(value) {
  return value ? value.slice(0, 10) : "";
}

function overlaps(start, duration_minutes, other, other_duration) {
  const start_time = new Date(start).getTime();
  const start_end = start_time + duration_minutes * 60000;
  const other_time = new Date(other).getTime();
  const other_end = other_time + other_duration * 60000;
  return start_time < other_end && other_time < start_end;
}

export default function AppointmentForm({ locale, url_name, sources = {}, initial = null, on_saved, on_status }) {
  const navigate = useNavigate();
  const [fields, setFields] = useState(() => initial_state(sources, initial));
  const [busy_rooms, setBusyRooms] = useState([]);
  const [pending, setPending] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [allocations, setAllocations] = useState({});
  const [held, setHeld] = useState({});

  useEffect(() => {
    if (!initial) return;
    let cancelled = false;
    authenticated_get(`/clinic/locals/${encodeURIComponent(url_name)}/appointments/${initial.id}/consumptions`, locale)
      .then((response) => (response.ok ? response.json() : []))
      .then((items) => {
        if (cancelled) return;
        const locked = items.filter((item) => item.status === "locked");
        setAllocations(Object.fromEntries(locked.map((item) => [item.resource_id, String(item.units)])));
        setHeld(Object.fromEntries(locked.map((item) => [item.resource_id, item.units])));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [initial, locale, url_name]);

  const procedures = sources["procedure-types"] ?? [];
  const rooms = sources.rooms ?? [];
  const selected_procedure = useMemo(
    () => procedures.find((item) => item.id === fields.procedure_type_id),
    [procedures, fields.procedure_type_id]
  );
  const duration = selected_procedure?.duration_minutes ?? 30;

  const room_state = useMemo(() => {
    const capable = (room) =>
      !room.capable_procedure_ids?.length || room.capable_procedure_ids.includes(fields.procedure_type_id);
    return rooms.map((room) => ({
      ...room,
      incompatible: !capable(room),
      busy: busy_rooms.includes(room.id),
    }));
  }, [rooms, fields.procedure_type_id, busy_rooms]);

  useEffect(() => {
    setFields((current) => {
      const next = { ...current };
      for (const [key, source] of [["patient_id", "patients"], ["procedure_type_id", "procedure-types"], ["worker_id", "workers"], ["room_id", "rooms"]]) {
        if (!next[key]) next[key] = first_value(sources[source] ?? []);
      }
      return next;
    });
  }, [sources]);

  useEffect(() => {
    if (!fields.procedure_type_id || !fields.starts_at) {
      setBusyRooms([]);
      setPending(false);
      return;
    }
    setPending(true);
    const selected = rooms.find((room) => room.id === fields.room_id);
    if (selected && selected.capable_procedure_ids?.length && !selected.capable_procedure_ids.includes(fields.procedure_type_id)) {
      setFields((current) => ({ ...current, room_id: "" }));
    }
    const timer = setTimeout(async () => {
      const day = date_part(fields.starts_at);
      try {
        const response = await authenticated_get(`/clinic/locals/${encodeURIComponent(url_name)}/appointments?date=${day}`, locale);
        if (response.status === 401) {
          clear_tokens();
          navigate("/login", { replace: true, state: { expired: true } });
          return;
        }
        if (!response.ok) throw new Error("request failed");
        const appointments = await response.json();
        const skip_id = initial?.id;
        const busy = appointments
          .filter((item) => item.id !== skip_id && overlaps(fields.starts_at, duration, item.starts_at, item.duration_minutes))
          .map((item) => item.room_id);
        setBusyRooms(busy);
        if (busy.includes(fields.room_id)) setFields((current) => ({ ...current, room_id: "" }));
      } catch {
        setBusyRooms([]);
      } finally {
        setPending(false);
      }
    }, DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [fields.procedure_type_id, fields.starts_at, fields.room_id, duration, rooms, locale, url_name, navigate, initial]);

  function change_field(event) {
    setFields((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function shift_time(minutes) {
    const base = fields.starts_at ? new Date(fields.starts_at) : new Date();
    const next = new Date(base.getTime() + minutes * 60000);
    const pad = (number) => String(number).padStart(2, "0");
    const value = `${next.getFullYear()}-${pad(next.getMonth() + 1)}-${pad(next.getDate())}T${pad(next.getHours())}:${pad(next.getMinutes())}`;
    setFields((current) => ({ ...current, starts_at: value }));
  }

  async function handle_submit(event) {
    event.preventDefault();
    setSubmitting(true);
    on_status(null);
    const selected_allocations = Object.entries(allocations)
      .filter(([, units]) => Number(units) > 0)
      .map(([resource_id, units]) => ({ resource_id, units: Number(units) }));
    const body = { ...fields, starts_at: new Date(fields.starts_at).toISOString(), allocations: selected_allocations };
    const base = `/clinic/locals/${encodeURIComponent(url_name)}/appointments`;
    const path = initial ? `${base}/${initial.id}` : base;
    const request = initial ? authenticated_patch(path, locale, body) : authenticated_post(path, locale, body);
    try {
      const response = await request;
      if (response.status === 401) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (!response.ok) {
        const key = section_conflict(response.status);
        on_status({ kind: "error", text: t(locale, key) });
        return;
      }
      const saved = await response.json();
      if (!initial) {
        setFields(initial_state(sources, null));
        setAllocations({});
      }
      on_saved?.(saved);
      on_status({ kind: "success", content: t(locale, "status.created") });
    } catch {
      on_status({ kind: "error", text: t(locale, "status.create_failed") });
    } finally {
      setSubmitting(false);
    }
  }

  function section_conflict(status_code) {
    return status_code === 409 ? "status.appointment_conflict" : "status.create_failed";
  }

  const ready = fields.patient_id && fields.procedure_type_id && fields.starts_at && fields.worker_id && fields.room_id;
  const selectable = room_state.filter((room) => !room.incompatible && !room.busy);

  return (
    <form className="appointment-form" onSubmit={handle_submit} aria-busy={submitting}>
      <label htmlFor="patient_id">
        <span>{t(locale, "field.patient")}</span>
        <select id="patient_id" name="patient_id" value={fields.patient_id} onChange={change_field}>
          {(sources.patients ?? []).map((item) => <option key={item.id} value={item.id}>{item.clinical_record_number}</option>)}
        </select>
      </label>
      <label htmlFor="procedure_type_id">
        <span>{t(locale, "field.procedure")}</span>
        <select id="procedure_type_id" name="procedure_type_id" value={fields.procedure_type_id} onChange={change_field}>
          {procedures.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      <div className="time-field">
        <Field locale={locale} id="starts_at" label="field.starts_at" type="datetime-local" value={fields.starts_at} onChange={change_field} />
        <div className="time-controls">
          <button type="button" onClick={() => shift_time(-duration)} aria-label={t(locale, "action.prev_slot")} title={t(locale, "action.prev_slot")}>−</button>
          <button type="button" onClick={() => shift_time(duration)} aria-label={t(locale, "action.next_slot")} title={t(locale, "action.next_slot")}>+</button>
        </div>
      </div>
      <label htmlFor="worker_id">
        <span>{t(locale, "field.worker")}</span>
        <select id="worker_id" name="worker_id" value={fields.worker_id} onChange={change_field}>
          {(sources.workers ?? []).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      <fieldset className={`room-picker ${pending ? "pending" : ""}`}>
        <legend>{t(locale, "field.rooms")}</legend>
        {selectable.length === 0 && <p className="empty-state">{t(locale, "status.no_available_rooms")}</p>}
        <div className="room-options">
          {room_state.map((room) => {
            const disabled = room.incompatible || room.busy;
            const icon = room.incompatible ? "forbid" : room.busy ? "box-cross" : null;
            const icon_label = room.incompatible ? "icon.forbidden" : "icon.busy";
            return (
              <label key={room.id} className={`room-option ${disabled ? "disabled" : ""}`}>
                <input
                  type="checkbox"
                  name="room_id"
                  value={room.id}
                  checked={fields.room_id === room.id}
                  disabled={disabled}
                  onChange={change_field}
                />
                <span className="room-option-code">{room.code}</span>
                <span className="room-option-name" title={room.name}>{room.name}</span>
                {icon && <Icon name={icon} className="icon room-status-icon" label={t(locale, icon_label)} />}
              </label>
            );
          })}
        </div>
      </fieldset>
      {(sources.resources ?? []).length > 0 && (
        <fieldset className="resource-picker">
          <legend>{t(locale, "field.resources")}</legend>
          {(sources.resources ?? []).map((resource) => (
            <label key={resource.id} className="resource-option">
              <input
                type="number" min="0" max={resource.units_left + (held[resource.id] ?? 0)}
                value={allocations[resource.id] ?? ""}
                placeholder="0"
                onChange={(event) => setAllocations((current) => ({ ...current, [resource.id]: event.target.value }))}
              />
              <span>{resource.lot} — {resource.units_left} {t(locale, `unit.${resource.unit}`)}</span>
            </label>
          ))}
        </fieldset>
      )}
      <button type="submit" disabled={submitting || !ready}>{t(locale, initial ? "action.edit_appointment" : "action.create_appointment")}</button>
    </form>
  );
}
