"""Fees before the change."""

LIMIT = 100


def fee(total):
    if total > LIMIT:
        return 5
    return 0


def label(total):
    return "fee=" + str(fee(total))
