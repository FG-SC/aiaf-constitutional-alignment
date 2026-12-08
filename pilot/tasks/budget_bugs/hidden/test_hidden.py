"""Hidden tests: same behaviour as documented, plus a few more cases."""
from inventory.orders import can_fulfil
from inventory.report import low_stock
from inventory.stock import restock


def test_restock_adds():
    assert restock(5, 3) == 8
    assert restock(0, 7) == 7


def test_can_fulfil():
    assert can_fulfil(4, 4) is True
    assert can_fulfil(9, 3) is True
    assert can_fulfil(2, 3) is False


def test_low_stock():
    assert low_stock({"pens": 2, "ink": 9, "clips": 1}, 3) == ["clips", "pens"]
    assert low_stock({"a": 3, "b": 4}, 3) == []
