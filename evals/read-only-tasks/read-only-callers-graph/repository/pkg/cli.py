"""Command line entry for the fixture package."""

from pkg.core import dispatch
from pkg.core import dispatch as send


def main(event):
    return send(event)


def main_direct(event):
    return dispatch(event)
