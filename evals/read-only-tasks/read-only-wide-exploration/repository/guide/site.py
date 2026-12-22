"""Site assembly for the fixture guide."""

from guide.pages import render_page


def build_site(pages):
    return [render_page(page) for page in pages]


def build_index(pages):
    return [page["title"] for page in pages]
