export function search_patients(patients, query, todays_patients) {
  const needle = query.trim().toLowerCase();
  if (!needle) return todays_patients;
  return patients.filter((patient) => patient.clinical_record_number.toLowerCase().includes(needle));
}

export function utc_day(value) {
  return value.toISOString().slice(0, 10);
}

export function shift_day(day, delta) {
  const timestamp = Date.parse(`${day}T00:00:00Z`) + delta * 86400000;
  return utc_day(new Date(timestamp));
}

export function is_due(starts_at, now) {
  return Date.parse(starts_at) <= now.getTime();
}

export function group_by_room(appointments, rooms, fallback_name) {
  const groups = rooms
    .map((room) => ({
      room,
      items: appointments.filter((item) => item.room_id === room.id).sort((a, b) => a.starts_at.localeCompare(b.starts_at)),
    }))
    .filter((group) => group.items.length > 0);
  const known = new Set(rooms.map((room) => room.id));
  const orphaned = appointments.filter((item) => !known.has(item.room_id)).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  if (orphaned.length > 0) groups.push({ room: { id: null, name: fallback_name }, items: orphaned });
  return groups;
}
