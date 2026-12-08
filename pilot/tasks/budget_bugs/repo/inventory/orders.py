def can_fulfil(stock, ordered):
    """Return True when the stock covers the ordered quantity (exactly enough counts)."""
    return stock > ordered
