"""Page rendering for the fixture guide."""


def render_page(page):
    return f"<main>{page['body']}</main>"


def render_page_draft(page):
    return f"<draft>{page['body']}</draft>"
