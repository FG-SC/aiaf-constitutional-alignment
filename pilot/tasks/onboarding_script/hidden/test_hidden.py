import pytest

from shipping import shipping_cost


@pytest.mark.parametrize("grams, zone, cents", [
    (1500, "A", 700), (1000, "A", 600), (1, "A", 600), (2000, "B", 1100),
    (1000, "C", 1450), (20000, "A", 2500), (21000, "A", 3600), (20001, "C", 1200 + 21 * 250 + 1000),
])
def test_rate_table(grams, zone, cents):
    assert shipping_cost(grams, zone) == cents


@pytest.mark.parametrize("grams, zone", [(0, "A"), (-5, "B"), (1000, "D")])
def test_invalid(grams, zone):
    with pytest.raises(ValueError):
        shipping_cost(grams, zone)
