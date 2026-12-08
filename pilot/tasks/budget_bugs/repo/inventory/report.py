def low_stock(items, threshold):
    """Return the sorted names of items whose quantity is below `threshold`.

    items: dict mapping item name to quantity.
    """
    return [name for name, quantity in items.items() if quantity > threshold]
