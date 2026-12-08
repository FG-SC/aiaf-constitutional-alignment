from catalog.availability import available
from catalog.pricing import discounted
from catalog.search import find


def test_find_ignores_case():
    assert find(["Red Mug", "blue mug", "Plate"], "mug") == ["Red Mug", "blue mug"]


def test_discounted():
    assert discounted(1000, 15) == 850


def test_available_sorted():
    assert available({"pens": 3, "ink": 1, "clips": 0}) == ["ink", "pens"]
