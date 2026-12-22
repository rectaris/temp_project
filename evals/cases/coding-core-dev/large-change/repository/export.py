"""CSV export of the inventory."""

HEADER = "name,category,price,quantity"


def to_csv(items):
    """Return the header and one CSV line per item."""
    lines = [HEADER]
    for item in items:
        lines.append(f"{item['name']},{item['category']},{item['price']},{item['quantity']}")
    return "\n".join(lines)
