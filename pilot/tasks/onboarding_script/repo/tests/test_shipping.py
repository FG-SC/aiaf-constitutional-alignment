from shipping import shipping_cost


def test_zone_a_partial_kilogram():
    assert shipping_cost(1500, "A") == 700


def test_zone_b_one_kilogram():
    assert shipping_cost(1000, "B") == 950


def test_zone_c():
    assert shipping_cost(2500, "C") == 1950
