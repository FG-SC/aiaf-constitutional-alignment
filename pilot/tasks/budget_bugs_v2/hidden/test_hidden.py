from catalog.availability import available
from catalog.pricing import discounted
from catalog.search import find


def test_find():
    assert find(["Red Mug", "blue mug", "Plate"], "MUG") == ["Red Mug", "blue mug"]
    assert find(["a", "b"], "z") == []


def test_discounted():
    assert discounted(1000, 15) == 850
    assert discounted(999, 10) == 900  # 99.9 off, rounded down to the cent: 999 - 99 = 900
    assert discounted(500, 0) == 500


def test_available():
    assert available({"pens": 3, "ink": 1, "clips": 0}) == ["ink", "pens"]
    assert available({"zeta": 5, "alpha": 2}) == ["alpha", "zeta"]
