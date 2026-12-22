"""Export for the fixture guide. render_page handles the page markup."""

from guide.pages import render_page


def export_all(pages):
    return "\n".join(render_page(page) for page in pages)
