DEFAULT_LOCALE = "en"

CATALOGS: dict[str, dict[str, str]] = {
    "en": {
        "clinic_not_found": "Clinic not found",
        "local_not_found": "Clinic location not found",
        "invalid_brand_color": "Brand color must be a hex color such as #1a2b3c",
        "invalid_telephone": "Telephone must be between 4 and 40 characters",
        "empty_name": "Name must not be empty",
        "invalid_email": "Email must be a valid address",
        "invalid_password": "Password must be at least 12 characters and include an uppercase letter, a number and a symbol",
        "email_already_exists": "An account with this email already exists",
    },
    "es": {
        "clinic_not_found": "Clínica no encontrada",
        "local_not_found": "Sede de la clínica no encontrada",
        "invalid_brand_color": "El color corporativo debe ser un color hexadecimal como #1a2b3c",
        "invalid_telephone": "El teléfono debe tener entre 4 y 40 caracteres",
        "empty_name": "El nombre no puede estar vacío",
        "invalid_email": "El correo electrónico debe ser una dirección válida",
        "invalid_password": "La contraseña debe tener al menos 12 caracteres e incluir una mayúscula, un número y un símbolo",
        "email_already_exists": "Ya existe una cuenta con este correo electrónico",
    },
}


def resolve_locale(accept_language: str | None) -> str:
    if not accept_language:
        return DEFAULT_LOCALE
    primary = accept_language.split(",")[0].split(";")[0].strip().lower().split("-")[0]
    return primary if primary in CATALOGS else DEFAULT_LOCALE


def translate(message_id: str, locale: str) -> str:
    return CATALOGS[locale][message_id]
