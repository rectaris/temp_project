"""Previews for the fixture guide."""

from guide.pages import render_page, render_page_draft


def show(page):
    return render_page(page)


def show_draft(page):
    return render_page_draft(page)
