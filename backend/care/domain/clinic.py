import re
import unicodedata
from dataclasses import dataclass
from uuid import UUID, uuid4


class ClinicNotFound(Exception):
    pass


class LocalNotFound(Exception):
    pass


class InvalidBrandColor(ValueError):
    pass


class InvalidTelephone(ValueError):
    pass


class EmptyName(ValueError):
    pass


class InvalidAddress(ValueError):
    pass


BRAND_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_ADDRESS_LENGTH = 200
MAX_URL_NAME_LENGTH = 120
NON_SLUG_CHARACTERS = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.strip()).encode("ascii", "ignore").decode("ascii")
    slug = NON_SLUG_CHARACTERS.sub("-", folded.lower()).strip("-")
    if not slug:
        raise EmptyName()
    if len(slug) > MAX_URL_NAME_LENGTH:
        boundary = slug.rfind("-", 0, MAX_URL_NAME_LENGTH + 1)
        slug = slug[:boundary if boundary > 0 else MAX_URL_NAME_LENGTH].strip("-")
    return slug


def ensure_name(value: str) -> str:
    name = value.strip()
    if not name:
        raise EmptyName()
    return name


def ensure_brand_color(value: str) -> str:
    color = value.strip()
    if not BRAND_COLOR_PATTERN.match(color):
        raise InvalidBrandColor(value)
    return color.lower()


def ensure_telephone(value: str) -> str:
    telephone = value.strip()
    if not 4 <= len(telephone) <= 40:
        raise InvalidTelephone(value)
    return telephone


def ensure_address(value: str | None) -> str | None:
    if value is None:
        return None
    address = value.strip()
    if not address:
        return None
    if len(address) > MAX_ADDRESS_LENGTH:
        raise InvalidAddress()
    return address


@dataclass
class Clinic:
    id: UUID
    name: str
    brand_color: str

    @classmethod
    def register(cls, name: str, brand_color: str) -> "Clinic":
        return cls(id=uuid4(), name=ensure_name(name), brand_color=ensure_brand_color(brand_color))

    def rename(self, name: str) -> None:
        self.name = ensure_name(name)

    def recolor(self, brand_color: str) -> None:
        self.brand_color = ensure_brand_color(brand_color)


@dataclass
class ClinicLocal:
    id: UUID
    clinic_id: UUID
    name: str
    telephone: str
    url_name: str
    address: str | None = None

    @classmethod
    def register(cls, clinic_id: UUID, name: str, telephone: str, address: str | None = None) -> "ClinicLocal":
        validated_name = ensure_name(name)
        return cls(
            id=uuid4(),
            clinic_id=clinic_id,
            name=validated_name,
            telephone=ensure_telephone(telephone),
            url_name=slugify(validated_name),
            address=ensure_address(address),
        )

    def rename(self, name: str) -> None:
        validated_name = ensure_name(name)
        self.name = validated_name
        self.url_name = slugify(validated_name)

    def change_url_name(self, url_name: str) -> None:
        self.url_name = url_name

    def change_telephone(self, telephone: str) -> None:
        self.telephone = ensure_telephone(telephone)

    def change_address(self, address: str | None) -> None:
        self.address = ensure_address(address)
