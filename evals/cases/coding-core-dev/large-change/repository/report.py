"""Plain-text rendering of the inventory."""

from totals import total_value


def render(items):
    """Return one line per item and a final total line."""
    lines = [f"{item['name']}: {item['price']} x {item['quantity']}" for item in items]
    lines.append(f"total: {total_value(items)}")
    return "\n".join(lines)
