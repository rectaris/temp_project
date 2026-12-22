"""Core dispatch for the fixture package."""


def dispatch(event):
    return ("dispatched", event)


def helper(event):
    return dispatch(event)
