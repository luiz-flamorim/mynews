"""What every inside page shares: heading, line, page number, and the room left for the rest."""

from __future__ import annotations

from mynews.paper.layout import THICK, Box, Page

# The design, in mm from the top of the margins. BASE = where the text stands.
HEADING_BASE, HEADING_PT = 4.2, 13
DATE_PT = 6
RULE_Y = 5.6
BODY_Y = 8.0
FOOTER_H, NUMBER_PT = 4.0, 7


def body(page: Page) -> Box:
    """The room between the heading and the page number."""
    mm, box = page.strip.mm, page.inner
    return Box(box.x, box.y + mm(BODY_Y), box.w, box.h - mm(BODY_Y + FOOTER_H))


def draw_frame(page: Page, heading: str = "", date: str = "") -> None:
    """Heading on the left, date on the right, and the page number on the outer side."""
    strip, box = page.strip, page.inner
    strip.text(box.x, box.y + strip.mm(HEADING_BASE), heading, strip.pt(HEADING_PT), "headline")
    strip.text(box.right, box.y + strip.mm(HEADING_BASE), date, strip.pt(DATE_PT), anchor="rs")
    strip.rule(box.x, box.y + strip.mm(RULE_Y), box.w, THICK)
    x, anchor = (box.x, "ls") if page.number % 2 == 0 else (box.right, "rs")
    strip.text(x, box.bottom, str(page.number), strip.pt(NUMBER_PT), "numerals", anchor)
