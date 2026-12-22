"""Order totals for the fixture shop."""

LIMIT = 100


def apply_discount(total, percent):
    if total > LIMIT:
        return total - percent
    return total
