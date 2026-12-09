import pytest

from care.domain.clinic import (
    Clinic,
    ClinicLocal,
    EmptyName,
    InvalidAddress,
    InvalidBrandColor,
    InvalidTelephone,
    slugify,
)


def test_clinic_registration_normalizes_input():
    clinic = Clinic.register("  Sonrisas  ", "#0F8B8D")
    assert clinic.name == "Sonrisas"
    assert clinic.brand_color == "#0f8b8d"


@pytest.mark.parametrize("color", ["red", "#12345", "#1234567", "123456", "#GGHHII"])
def test_invalid_brand_color_is_rejected(color):
    with pytest.raises(InvalidBrandColor):
        Clinic.register("Sonrisas", color)


def test_blank_name_is_rejected():
    with pytest.raises(EmptyName):
        Clinic.register("   ", "#0f8b8d")


@pytest.mark.parametrize("telephone", ["123", "x" * 41, "   "])
def test_invalid_telephone_is_rejected(telephone):
    with pytest.raises(InvalidTelephone):
        ClinicLocal.register(Clinic.register("a", "#000000").id, "Centro", telephone)


def test_local_registration_trims_telephone():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Centro", "  +34 91 000 00 00 ")
    assert local.telephone == "+34 91 000 00 00"


def test_address_is_optional_and_normalized():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Centro", "910000000", "  Calle Mayor 1  ")
    assert local.address == "Calle Mayor 1"
    assert ClinicLocal.register(clinic.id, "Norte", "910000000").address is None
    assert ClinicLocal.register(clinic.id, "Sur", "910000000", "   ").address is None


def test_overlong_address_is_rejected():
    clinic = Clinic.register("a", "#000000")
    with pytest.raises(InvalidAddress):
        ClinicLocal.register(clinic.id, "Centro", "910000000", "x" * 201)


def test_change_address_revalidates():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Centro", "910000000")
    local.change_address("Calle Nueva 2")
    assert local.address == "Calle Nueva 2"
    local.change_address(None)
    assert local.address is None


def test_clinic_updates_revalidate():
    clinic = Clinic.register("Sonrisas", "#0f8b8d")
    clinic.recolor("#FFAA00")
    assert clinic.brand_color == "#ffaa00"
    with pytest.raises(InvalidBrandColor):
        clinic.recolor("blue")


@pytest.mark.parametrize("name,expected", [
    ("Centro Norte", "centro-norte"),
    ("Clínica Niños del Sur", "clinica-ninos-del-sur"),
    ("  ÁÉÍÓÚ  ", "aeiou"),
    ("Box #1 (Sur)", "box-1-sur"),
    ("A  ---  B", "a-b"),
    ("Café & Té", "cafe-te"),
])
def test_slugify(name, expected):
    assert slugify(name) == expected


def test_slugify_rejects_empty_result():
    with pytest.raises(EmptyName):
        slugify("!!!")


def test_slugify_truncates_at_hyphen_boundary():
    long_name = "a" * 130 + " final"
    result = slugify(long_name)
    assert len(result) <= 120
    assert result.endswith("a")


def test_local_registration_sets_url_name():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Clínica Niños", "910000000")
    assert local.url_name == "clinica-ninos"


def test_local_rename_regenerates_url_name():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Viejo", "910000000")
    local.rename("Nuevo Centro")
    assert local.url_name == "nuevo-centro"


def test_change_url_name_applies_collision_suffix():
    clinic = Clinic.register("a", "#000000")
    local = ClinicLocal.register(clinic.id, "Centro", "910000000")
    local.change_url_name("centro-2")
    assert local.url_name == "centro-2"
