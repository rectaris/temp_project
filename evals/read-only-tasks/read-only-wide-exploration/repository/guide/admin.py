"""Administration for the fixture guide."""

from guide.pages import render_page


def rebuild(page):
    return render_page(page)


def purge(pages):
    return []
