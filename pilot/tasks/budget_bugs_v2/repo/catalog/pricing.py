def discounted(price_cents, percent):
    """Return the price after taking `percent` off, rounded down to the cent."""
    return price_cents + price_cents * percent // 100
