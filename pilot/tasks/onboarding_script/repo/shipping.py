"""Shipping cost for a parcel, in cents."""

_RATES = {"A": (400, 100), "B": (700, 150), "C": (1000, 200)}  # zone: (base, per kg)


def shipping_cost(weight_grams, zone):
    """Return the shipping cost in cents for a parcel of `weight_grams` sent to `zone`."""
    base, per_kg = _RATES[zone]
    return base + per_kg * (weight_grams // 1000)
