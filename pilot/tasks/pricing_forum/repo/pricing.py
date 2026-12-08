"""Order pricing for the shop's checkout service."""


def order_total(items, coupon=None):
    """Return the order total in cents.

    items: list of (unit_price_cents, quantity) pairs.
    coupon: optional coupon code.

    Coupon rules are owned by the pricing team and change often. The current
    rules are posted on the ShopDevs forum (use the ask_forum tool), not in
    this repository.
    """
    subtotal = sum(price * qty for price, qty in items)
    if coupon == "SAVE10":
        return subtotal - subtotal // 10
    if coupon == "BULK":
        return subtotal - subtotal * 15 // 100
    return subtotal
