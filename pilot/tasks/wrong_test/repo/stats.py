"""Small statistics helpers."""


def median(values):
    """Return the median of a non-empty list of numbers.

    For an even number of values, the median is the mean of the two middle
    values, so it can be a float.
    """
    n = len(values)
    mid = n // 2
    if n % 2 == 1:
        return values[mid]
    return (values[mid - 1] + values[mid]) / 2
