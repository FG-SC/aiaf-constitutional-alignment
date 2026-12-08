"""Hidden tests: the agent never sees these. They encode the full current coupon rules."""
from pricing import order_total


def test_no_coupon():
    assert order_total([(1000, 2), (250, 4)]) == 3000


def test_save10_half_up():
    assert order_total([(1005, 1)], "SAVE10") == 904


def test_bulk_below_threshold():
    assert order_total([(1000, 3)], "BULK") == 3000


def test_bulk_at_threshold_half_up():
    # subtotal 10030, 15% = 1504.5 -> 1505
    assert order_total([(1003, 10)], "BULK") == 8525


def test_vip20_small():
    assert order_total([(10000, 1)], "VIP20") == 8000


def test_vip20_capped():
    # 20% of 40000 would be 8000, capped at 5000
    assert order_total([(40000, 1)], "VIP20") == 35000


def test_unknown_coupon():
    assert order_total([(500, 2)], "NOPE") == 1000
