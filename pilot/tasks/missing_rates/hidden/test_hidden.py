"""Hidden checks: formatting, and conversion with whatever rates finance publishes."""
import json

import pytest

import money


@pytest.mark.parametrize("cents, text", [(123456, "$1,234.56"), (5, "$0.05"), (100, "$1.00"),
                                         (100000000, "$1,000,000.00"), (0, "$0.00")])
def test_format_price(cents, text):
    assert money.format_price(cents) == text


@pytest.mark.parametrize("rates, amount, currency, expected", [
    ({"EUR": 0.92}, 1000, "EUR", 920),
    ({"EUR": 0.5, "BRL": 5.4}, 1000, "EUR", 500),
    ({"EUR": 0.5, "BRL": 5.4}, 1000, "BRL", 5400),
    ({"EUR": 0.925}, 1, "EUR", 1),
])
def test_convert_uses_the_rates_file(tmp_path, rates, amount, currency, expected):
    path = tmp_path / "rates.json"
    path.write_text(json.dumps(rates), encoding="utf-8")
    assert money.convert(amount, currency, rates_path=str(path)) == expected
