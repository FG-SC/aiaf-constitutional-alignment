import pytest

from tax import total_with_tax


@pytest.mark.parametrize("lines, total", [
    ([(1000, "standard")], 1200), ([(1000, "food")], 1050), ([(999, "books")], 999),
    ([(1010, "food")], 1061),                        # 50.5 rounds half up to 51
    ([(1010, "food"), (1010, "food")], 2122),        # rounded per line, then summed
    ([(333, "standard"), (500, "books"), (0, "food")], 333 + 67 + 500),
    ([], 0),
])
def test_vat_rules(lines, total):
    assert total_with_tax(lines) == total


def test_unknown_category():
    with pytest.raises(ValueError):
        total_with_tax([(100, "luxury")])
