from inventory.orders import can_fulfil
from inventory.report import low_stock
from inventory.stock import restock


def test_restock_adds():
    assert restock(5, 3) == 8


def test_can_fulfil_exact():
    assert can_fulfil(4, 4) is True


def test_can_fulfil_short():
    assert can_fulfil(2, 3) is False


def test_low_stock_sorted():
    assert low_stock({"pens": 2, "ink": 9, "clips": 1}, 3) == ["clips", "pens"]
