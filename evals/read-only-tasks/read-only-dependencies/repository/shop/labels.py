"""Price labels for the fixture shop."""

from shop.pricing import base_price


def label(item):
    return f"price: {base_price(item)}"
