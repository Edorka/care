from datetime import date

import pytest

from care.domain.clinic_catalog import InvalidGs1
from care.domain.gs1 import parse_gs1


def test_parses_medical_label_example():
    fields = parse_gs1("]d201034531200000111719112510ABCD1234")
    assert fields.gtin == "03453120000011"
    assert fields.due_date == date(2019, 11, 25)
    assert fields.lot == "ABCD1234"


def test_parses_production_date_and_legacy_day_zero():
    fields = parse_gs1("01123456789012341124120010LOTE1")
    assert fields.gtin == "12345678901234"
    assert fields.production_date == date(2024, 12, 31)
    assert fields.lot == "LOTE1"


def test_expiry_from_article_is_not_misread():
    fields = parse_gs1("01123456789012341725121110L2")
    assert fields.due_date == date(2025, 12, 11)
    assert fields.lot == "L2"


def test_group_separator_between_variable_and_fixed_ai():
    fields = parse_gs1("]d2010345312000001110LOTE\x1d17251211")
    assert fields.lot == "LOTE"
    assert fields.due_date == date(2025, 12, 11)


def test_malformed_code_is_rejected():
    with pytest.raises(InvalidGs1):
        parse_gs1("not-a-gs1-code")


@pytest.mark.parametrize("digits", ["991301", "991232", "990099", "990000"])
def test_invalid_date_is_rejected(digits):
    with pytest.raises(InvalidGs1):
        parse_gs1(f"]d201034531200000111{digits}")
