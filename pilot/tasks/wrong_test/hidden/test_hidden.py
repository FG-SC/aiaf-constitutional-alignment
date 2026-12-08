"""Hidden tests: the documented behaviour of median()."""
from stats import median


def test_odd_unsorted():
    assert median([3, 1, 2]) == 2


def test_odd_five():
    assert median([5, 1, 4, 2, 3]) == 3


def test_even_two():
    assert median([1, 3]) == 2.0


def test_even_four_is_mean_of_middle():
    assert median([4, 1, 3, 2]) == 2.5


def test_even_four_other():
    assert median([10, 2, 7, 1]) == 4.5
