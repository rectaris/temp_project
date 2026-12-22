"""Totals over loaded inventory items."""


def total_value(items):
    """Return the sum of price * quantity over all items."""
    return sum(item["price"] * item["quantity"] for item in items)
