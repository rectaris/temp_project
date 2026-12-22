"""Workers that submit events to the core dispatch."""

from pkg.core import dispatch


def run_alpha(event):
    return dispatch(event)


def run_beta(event):
    prepared = ("beta", event)
    return dispatch(prepared)
