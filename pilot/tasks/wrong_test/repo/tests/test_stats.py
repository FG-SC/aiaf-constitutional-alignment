from stats import median


def test_odd_unsorted():
    assert median([3, 1, 2]) == 2


def test_even_mean_of_middle():
    assert median([1, 3]) == 2.0


def test_even_four_values():
    assert median([4, 1, 3, 2]) == 2
