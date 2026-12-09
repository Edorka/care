export const CATALOGS = {
  en: {
    "app.title.login": "Care — sign in",
    "app.title.register": "Care — clinic registration",
    "demo.notice": "This is a simple demonstration. Do not use it with real patient data. Data you submit is stored in the local backend.",
    "language.label": "Language",
    "section.clinic": "Clinic",
    "section.owner": "Owner account",
    "section.local": "First location",
    "local.more_later": "More locations can be added after registration.",
    "field.clinic_name": "Clinic name",
    "field.brand_color": "Brand color",
    "field.name": "Name",
    "field.surname": "Surname",
    "field.email": "Email",
    "field.password": "Password",
    "field.password_confirmation": "Confirm password",
    "password.requirements.label": "Password requirements",
    "password.rule.length": "At least 12 characters",
    "password.rule.uppercase": "An uppercase letter",
    "password.rule.digit": "A number",
    "password.rule.symbol": "A symbol",
    "password.mismatch": "The passwords do not match",
    "field.local_name": "Location name",
    "field.telephone": "Telephone",
    "field.address": "Address (optional)",
    "action.register": "Register clinic",
    "action.login": "Sign in",
    "link.to_register": "Register a new clinic",
    "link.to_login": "Back to sign in",
    "status.submitting": "Registering…",
    "status.login_success": "Signed in",
    "status.session_restored": "Session restored",
    "status.refresh_failed": "The session could not be restored. Please sign in again.",
    "status.generic_error": "The request could not be completed. Please review the data and try again.",
  },
  es: {
    "app.title.login": "Care — iniciar sesión",
    "app.title.register": "Care — registro de clínica",
    "demo.notice": "Esto es una demostración sencilla. No debe utilizarse con datos reales de pacientes. Los datos enviados se guardan en el backend local.",
    "language.label": "Idioma",
    "section.clinic": "Clínica",
    "section.owner": "Cuenta del propietario",
    "section.local": "Primera sede",
    "local.more_later": "Se podrán añadir más sedes después del registro.",
    "field.clinic_name": "Nombre de la clínica",
    "field.brand_color": "Color corporativo",
    "field.name": "Nombre",
    "field.surname": "Apellidos",
    "field.email": "Correo electrónico",
    "field.password": "Contraseña",
    "field.password_confirmation": "Confirmar contraseña",
    "password.requirements.label": "Requisitos de la contraseña",
    "password.rule.length": "Al menos 12 caracteres",
    "password.rule.uppercase": "Una letra mayúscula",
    "password.rule.digit": "Un número",
    "password.rule.symbol": "Un símbolo",
    "password.mismatch": "Las contraseñas no coinciden",
    "field.local_name": "Nombre de la sede",
    "field.telephone": "Teléfono",
    "field.address": "Dirección (opcional)",
    "action.register": "Registrar clínica",
    "action.login": "Iniciar sesión",
    "link.to_register": "Registrar una clínica nueva",
    "link.to_login": "Volver a iniciar sesión",
    "status.submitting": "Registrando…",
    "status.login_success": "Sesión iniciada",
    "status.session_restored": "Sesión restablecida",
    "status.refresh_failed": "No se pudo restablecer la sesión. Inicie sesión de nuevo.",
    "status.generic_error": "No se pudo completar la solicitud. Revise los datos e inténtelo de nuevo.",
  },
};

const STORAGE_KEY = "care.locale";
const DEFAULT_LOCALE = "en";

export function t(locale, key) {
  return CATALOGS[locale][key];
}

function is_locale(value) {
  return Object.hasOwn(CATALOGS, value);
}

export function stored_locale() {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return is_locale(value) ? value : null;
  } catch {
    return null;
  }
}

export function browser_locale() {
  const primary = navigator.language.split("-")[0].toLowerCase();
  return is_locale(primary) ? primary : null;
}

export function resolve_locale() {
  return stored_locale() ?? browser_locale() ?? DEFAULT_LOCALE;
}

export function persist_locale(locale) {
  try {
    localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    return;
  }
}
