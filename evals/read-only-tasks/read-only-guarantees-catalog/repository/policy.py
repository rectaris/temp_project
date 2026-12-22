"""Admission policy for the fixture service."""

MAX_ITEMS = 8
ALLOWED_KINDS = ("alpha", "beta")


def admit(kind, items):
    if kind not in ALLOWED_KINDS:
        return False
    if len(items) > MAX_ITEMS:
        return False
    return all(check(item) for item in items)


def check(item):
    return isinstance(item, str) and 0 < len(item) <= 40
