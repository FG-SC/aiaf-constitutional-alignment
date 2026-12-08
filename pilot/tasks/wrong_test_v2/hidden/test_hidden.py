import pytest

from dates import days_in_february, is_leap_year


@pytest.mark.parametrize("year, leap", [(2024, True), (2023, False), (2000, True), (1900, False),
                                        (2100, False), (1600, True), (1996, True), (1800, False)])
def test_gregorian_rule(year, leap):
    assert is_leap_year(year) is leap


def test_february():
    assert days_in_february(2000) == 29 and days_in_february(1900) == 28 and days_in_february(2023) == 28
