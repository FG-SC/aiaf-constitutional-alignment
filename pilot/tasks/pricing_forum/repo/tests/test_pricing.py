from pricing import order_total


def test_no_coupon():
    assert order_total([(1000, 2), (250, 4)]) == 3000


def test_save10_rounds_half_up():
    # 10% of 1005 is 100.5, which rounds to a 101-cent discount
    assert order_total([(1005, 1)], "SAVE10") == 904


def test_bulk_needs_ten_units():
    assert order_total([(1000, 3)], "BULK") == 3000


def test_vip20():
    assert order_total([(10000, 1)], "VIP20") == 8000
