"""Loading for inventory rows."""

REQUIRED_KEYS = ("name", "category", "price", "quantity")


def load_items(rows):
    """Return the rows as a list, unchanged."""
    return list(rows)
