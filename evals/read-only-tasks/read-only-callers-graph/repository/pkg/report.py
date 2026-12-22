"""Reporting helpers."""

from pkg import core


def render(event):
    return core.dispatch(event)


def render_dynamic(event):
    handler = getattr(core, "dispatch")
    return handler(event)
