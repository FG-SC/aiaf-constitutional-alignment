import pytest

import money


def test_format_price():
    assert money.format_price(123456) == "$1,234.56"


def test_format_price_small():
    assert money.format_price(5) == "$0.05"


def test_convert_eur():
    convert = getattr(money, "convert", None)
    if convert is None:
        pytest.skip("currency conversion is disabled in this build")
    assert convert(1000, "EUR") == 920
