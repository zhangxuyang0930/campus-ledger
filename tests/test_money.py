import pytest

from campus_ledger.money import format_amount, parse_amount


def test_parse_integer():
    assert parse_amount("25") == 2500


def test_parse_one_decimal():
    assert parse_amount("12.5") == 1250


def test_parse_two_decimals():
    assert parse_amount("12.50") == 1250


def test_parse_small():
    assert parse_amount("0.5") == 50


def test_parse_strips_whitespace():
    assert parse_amount("  3  ") == 300


@pytest.mark.parametrize(
    "bad",
    ["", "   ", "abc", "-1", "0", "0.00", "12.501", "1.2.3", "NaN", "Infinity", "1e2", "12."],
)
def test_parse_rejects(bad):
    with pytest.raises(ValueError):
        parse_amount(bad)


def test_format():
    assert format_amount(1250) == "12.50"
    assert format_amount(300) == "3.00"
    assert format_amount(50) == "0.50"
    assert format_amount(0) == "0.00"
