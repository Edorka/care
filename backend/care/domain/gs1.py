from dataclasses import dataclass
from datetime import date, timedelta

from care.domain.clinic_catalog import InvalidGs1

GROUP_SEPARATOR = "\x1d"
SYMBOLOGY_PREFIX = "]d2"
DATE_PREFIXES = {"11", "15", "17"}
GTIN_LENGTH = 14
DATE_LENGTH = 6


@dataclass
class Gs1Fields:
    gtin: str = ""
    lot: str = ""
    production_date: date | None = None
    due_date: date | None = None


def _decode_date(value: str) -> date:
    if len(value) != DATE_LENGTH or not value.isdigit():
        raise InvalidGs1()
    year = int(value[:2])
    month = int(value[2:4])
    day = int(value[4:])
    if not 1 <= month <= 12:
        raise InvalidGs1()
    current_year = date.today().year % 100
    century = 2000 if year <= (current_year + 50) % 100 else 1900
    try:
        if day == 0:
            if month == 12:
                return date(century + year, 12, 31)
            return date(century + year, month + 1, 1) - timedelta(days=1)
        return date(century + year, month, day)
    except ValueError:
        raise InvalidGs1() from None


def parse_gs1(raw: str) -> Gs1Fields:
    text = raw.strip()
    if text.startswith(SYMBOLOGY_PREFIX):
        text = text[len(SYMBOLOGY_PREFIX):]
    text = text.replace(GROUP_SEPARATOR, " ")
    fields = Gs1Fields()
    position = 0
    while position < len(text):
        if text[position] == " ":
            position += 1
            continue
        identifier = text[position:position + 2]
        if not identifier.isdigit():
            raise InvalidGs1()
        position += 2
        if identifier == "01":
            value = text[position:position + GTIN_LENGTH]
            if len(value) != GTIN_LENGTH or not value.isdigit():
                raise InvalidGs1()
            fields.gtin = value
            position += GTIN_LENGTH
        elif identifier == "10":
            end = text.find(" ", position)
            if end == -1:
                end = len(text)
            fields.lot = text[position:end]
            position = end
        elif identifier in DATE_PREFIXES:
            value = text[position:position + DATE_LENGTH]
            decoded = _decode_date(value)
            if identifier == "11":
                fields.production_date = decoded
            elif identifier == "17":
                fields.due_date = decoded
            position += DATE_LENGTH
        else:
            raise InvalidGs1()
    return fields
