"""Pricing rules for the fixture shop."""


def base_price(item):
    return item["cost"] + 10


def discounted(item):
    return base_price(item) - 5


def tax(item):
    return item["cost"] // 10
