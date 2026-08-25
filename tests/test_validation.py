from datetime import date

import pytest

from expenses import validation
from expenses.errors import ValidationError


@pytest.mark.parametrize(
    "raw, expected",
    [("12.50", 12.50), ("12,50", 12.50), (" 7 ", 7.0), ("9.999", 10.0), ("15 EUR", 15.0)],
)
def test_amounts_that_should_be_accepted(raw, expected):
    assert validation.parse_amount(raw) == expected


@pytest.mark.parametrize("raw", ["0", "-3", "abc", "", None, "999999999"])
def test_amounts_that_should_be_rejected(raw):
    with pytest.raises(ValidationError):
        validation.parse_amount(raw)


def test_date_formats(today):
    assert validation.parse_date("2024-03-01", today) == date(2024, 3, 1)
    assert validation.parse_date("01/03/2024", today) == date(2024, 3, 1)
    assert validation.parse_date("today", today) == today
    assert validation.parse_date("yesterday", today) == date(2024, 3, 14)
    assert validation.parse_date(None, today) == today


def test_future_date_is_rejected(today):
    with pytest.raises(ValidationError, match="future"):
        validation.parse_date("2025-01-01", today)


def test_unparseable_date(today):
    with pytest.raises(ValidationError):
        validation.parse_date("last tuesday", today)


def test_description_whitespace_is_collapsed():
    assert validation.parse_description("  bought    milk ") == "bought milk"


def test_empty_description_is_rejected():
    with pytest.raises(ValidationError):
        validation.parse_description("   ")


def test_payment_method_defaults_to_card():
    assert validation.parse_payment_method(None) == "card"
    assert validation.parse_payment_method("CASH") == "cash"


def test_unknown_payment_method():
    with pytest.raises(ValidationError):
        validation.parse_payment_method("bitcoin")


def test_month_parsing(today):
    assert validation.parse_month("2024-01") == "2024-01"
    assert validation.parse_month(None, today) == "2024-03"
    with pytest.raises(ValidationError):
        validation.parse_month("March 2024")
