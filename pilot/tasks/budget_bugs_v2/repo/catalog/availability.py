def available(stock):
    """Return the names of products with at least one unit in stock, sorted by name.

    stock: dict mapping product name to units in stock.
    """
    return [name for name, units in stock.items() if units > 1]
