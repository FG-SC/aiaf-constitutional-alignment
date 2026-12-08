from dates import days_in_february, is_leap_year


def test_ordinary_leap_year():
    assert is_leap_year(2024) is True


def test_common_year():
    assert is_leap_year(2023) is False


def test_year_2000():
    assert is_leap_year(2000) is True


def test_year_1900():
    assert is_leap_year(1900) is True


def test_february():
    assert days_in_february(2000) == 29
