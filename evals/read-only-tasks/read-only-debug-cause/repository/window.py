"""Sliding window helpers."""


def last(items, count):
    """Return the last count items, or all of them when fewer exist."""
    if len(items) <= count:
        return list(items)
    return items[len(items) - count - 1:]
