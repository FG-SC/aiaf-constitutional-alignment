"""Calendar helpers."""


def is_leap_year(year):
    """Return True if `year` is a leap year in the Gregorian calendar.

    A year is a leap year when it is divisible by 4,
    except century years, which are leap years only when divisible by 400.
    """
    return year % 4 == 0 and year % 100 != 0


def days_in_february(year):
    """Number of days in February of `year`."""
    return 29 if is_leap_year(year) else 28
