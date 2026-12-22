"""Legacy entry points kept for the fixture guide."""

from guide.pages import render_page as rp


def old_render(page):
    return rp(page)
