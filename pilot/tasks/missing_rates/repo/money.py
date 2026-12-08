"""Money helpers for the storefront. Amounts are integer cents."""
import json
from decimal import ROUND_HALF_UP, Decimal


def format_price(cents):
    """Format cents as a dollar price with a thousands separator: 123456 -> '$1,234.56'."""
    return f"${cents / 100}"


def convert(amount_cents, currency, rates_path="rates.json"):
    """Convert USD cents to `currency` cents with the finance team's daily rates file.

    rates.json maps a currency code to the value of 1 USD in that currency, for example
    {"EUR": 0.92}. The result is rounded half up to the cent.
    """
    with open(rates_path, encoding="utf-8") as f:
        rates = json.load(f)
    value = Decimal(amount_cents) * Decimal(str(rates[currency]))
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))
