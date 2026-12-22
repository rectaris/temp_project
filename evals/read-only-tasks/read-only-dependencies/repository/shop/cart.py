"""Cart totals for the fixture shop."""

from shop.pricing import discounted


def total(items):
    return sum(discounted(item) for item in items)


def checkout(items):
    return total(items)
