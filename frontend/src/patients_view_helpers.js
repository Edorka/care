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
