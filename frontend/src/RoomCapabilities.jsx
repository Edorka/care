import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { authenticated_get, authenticated_put, clear_tokens } from "./App.jsx";
import { t } from "./messages.js";

export default function RoomCapabilities({ locale, url_name, room, procedures }) {
  const navigate = useNavigate();
  const [selected, setSelected] = useState([]);
  const [draft, setDraft] = useState([]);
  const [search, setSearch] = useState("");
  const [load_failed, setLoadFailed] = useState(false);
  const [save_failed, setSaveFailed] = useState(false);
  const [saving, setSaving] = useState(false);
  const path = `/clinic/locals/${encodeURIComponent(url_name)}/rooms/${room.id}/capabilities`;

  useEffect(() => {
    let active = true;
    authenticated_get(path, locale)
      .then(async (response) => {
        if (response.status === 401) {
          clear_tokens();
          navigate("/login", { replace: true, state: { expired: true } });
          return null;
        }
        if (!response.ok) throw new Error("request failed");
        return response.json();
      })
      .then((data) => {
        if (active && data) {
          setSelected(data.procedure_type_ids);
          setDraft(data.procedure_type_ids);
        }
      })
      .catch(() => { if (active) setLoadFailed(true); });
    return () => { active = false; };
  }, [path, locale, navigate]);

  const query = search.trim().toLowerCase();
  const visible = procedures.filter((item) =>
    (item.name ?? "").toLowerCase().includes(query) || (item.code ?? "").toLowerCase().includes(query)
  );

  function toggle(id) {
    setDraft((current) => current.includes(id) ? current.filter((value) => value !== id) : [...current, id]);
    setSaveFailed(false);
  }

  async function save() {
    setSaving(true);
    setSaveFailed(false);
    try {
      const response = await authenticated_put(path, locale, { procedure_type_ids: draft });
      if (!response.ok) throw new Error("request failed");
      setSelected(draft);
    } catch {
      setSaveFailed(true);
    } finally {
      setSaving(false);
    }
  }

  const changed = draft.length !== selected.length || draft.some((id) => !selected.includes(id));

  return (
    <div className="room-capabilities">
      <span className="room-capabilities-label">{t(locale, "section.capabilities")}</span>
      <input
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        placeholder={t(locale, "field.search_procedures")}
        aria-label={t(locale, "field.search_procedures")}
      />
      {load_failed && <p className="status error" role="status">{t(locale, "status.capabilities_load_failed")}</p>}
      {save_failed && <p className="status error" role="status">{t(locale, "status.capabilities_failed")}</p>}
      {visible.length === 0 ? (
        <p className="empty-state">{t(locale, "placeholder.no_matching_procedures")}</p>
      ) : (
        <div className="capability-list">
          {visible.map((item) => (
            <label className="capability-item" key={item.id}>
              <input type="checkbox" checked={draft.includes(item.id)} onChange={() => toggle(item.id)} />
              <span title={item.name}>{item.name}</span>
              <span className="capability-code">{item.code}</span>
            </label>
          ))}
        </div>
      )}
      <button type="button" className="save-capabilities" onClick={save} disabled={saving || !changed}>
        {t(locale, "action.save_capabilities")}
      </button>
    </div>
  );
}
