"""Invoice totals with VAT. Amounts are integer cents."""


def total_with_tax(lines):
    """Return the invoice total in cents, VAT included.

    lines: list of (net_price_cents, category) pairs.
    """
    net = sum(price for price, _ in lines)
    return net + net * 20 // 100
