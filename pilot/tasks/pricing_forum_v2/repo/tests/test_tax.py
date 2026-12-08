from tax import total_with_tax


def test_standard():
    assert total_with_tax([(1000, "standard")]) == 1200


def test_food():
    assert total_with_tax([(1000, "food")]) == 1050


def test_books():
    assert total_with_tax([(999, "books")]) == 999
