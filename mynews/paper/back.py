"""The back cover, from the original drawing: name, title, picture, QR code and the games' answers.

Everything on it comes from [back] in config/settings.toml. Empty settings are left out.
"""

from __future__ import annotations

import io

import segno
from PIL import Image

from mynews.config import Settings
from mynews.paper.games import Games
from mynews.paper.layout import BLACK, MEDIUM, Page
from mynews.paper.sudoku import draw_solution
from mynews.paper.word_search import WordSearch

# The design, in mm from the top left corner of the margins. BASE = where the text stands.
LOGO_Y, LOGO_W = 0.8, 14.4
TITLE_BASE, TITLE_PT = 13.7, 29          # smaller if it's too wide
TITLE_RULE, RULE_SPACE = 15.8, 1.5       # the space left around letters that hang below the line
PICTURE_X, PICTURE_Y, PICTURE_W = 4.4, 18.9, 28.7

QR_MIDDLE, QR_Y, QR_W = 49.0, 22.9, 22.0
QR_CORRECTION = "m"                      # still readable with 15% of it damaged
NOTE_BASE, NOTE_PT = 49.2, 6

ANSWERS_TOP, ANSWERS_BOTTOM = 53.8, 69.7
ANSWERS_BASE, ANSWERS_PT = 57.0, 6.5
BOARD_SPACE = 1.0                        # above and below the Sudoku, together
WORDS_X, WORDS_BASE, WORDS_LEADING = 12.0, 2.9, 2.75
WORDS_PT, WORDS_PER_COLUMN = 5.5, 5
WORD_X, WORDS_GAP = 4.3, 1.5             # from the square's name to its word; before the Sudoku


def draw_back(page: Page, settings: Settings, url: str, games: Games | None) -> None:
    strip, mm, box, back = page.strip, page.strip.mm, page.inner, settings.back
    if back["logo"]:
        strip.drawing(back["logo"], box.x, box.y + mm(LOGO_Y), mm(LOGO_W))
    if back["title"]:
        size = strip.fit_size(back["title"], strip.pt(TITLE_PT), "headline", box.w)
        strip.text(box.x, box.y + mm(TITLE_BASE), back["title"], size, "headline")
        draw_title_rule(page)
    if back["picture"]:
        strip.drawing(back["picture"], box.x + mm(PICTURE_X), box.y + mm(PICTURE_Y), mm(PICTURE_W))
    code = qr_code(url, mm(QR_W))
    middle = box.x + mm(QR_MIDDLE)
    strip.paste(code, middle - code.width // 2, box.y + mm(QR_Y) + (mm(QR_W) - code.height) // 2)
    strip.text(middle, box.y + mm(NOTE_BASE), back["note"], strip.pt(NOTE_PT), anchor="ms")
    if games:
        draw_answers(page, back["answers_title"], games)


def draw_title_rule(page: Page) -> None:
    """A line under the title that stops on both sides of letters that hang below it, like "p"."""
    strip, box = page.strip, page.inner
    y, space = box.y + strip.mm(TITLE_RULE), strip.mm(RULE_SPACE)
    band = strip.image.crop((box.x, y - 1, box.right, y + MEDIUM + 1)).convert("L")
    has_ink = [band.crop((i, 0, i + 1, band.height)).getextrema()[0] == BLACK for i in range(band.width)]
    for i in range(band.width):
        if not any(has_ink[max(0, i - space):i + space + 1]):
            strip.rule(box.x + i, y, 1, MEDIUM)


def qr_code(url: str, width: int) -> Image.Image:
    """A QR code up to this wide, with whole dots per square so every edge is sharp."""
    code = segno.make(url, error=QR_CORRECTION, micro=False)
    squares, _ = code.symbol_size(border=0)
    png = io.BytesIO()
    code.save(png, kind="png", border=0, scale=max(1, width // squares))
    return Image.open(png).convert("1")


def draw_answers(page: Page, title: str, games: Games) -> None:
    """Between two lines: the hidden words with the square where they start, and the finished Sudoku."""
    strip, mm, box = page.strip, page.strip.mm, page.inner
    top, bottom = box.y + mm(ANSWERS_TOP), box.y + mm(ANSWERS_BOTTOM)
    strip.rule(box.x, top, box.w, MEDIUM)
    strip.rule(box.x, bottom, box.w, MEDIUM)
    strip.text(box.x, box.y + mm(ANSWERS_BASE), title, strip.pt(ANSWERS_PT))
    top += MEDIUM

    square = (bottom - top - mm(BOARD_SPACE)) // 9
    board_x = box.right - square * 9 - 1
    draw_solution(strip, board_x, top + (bottom - top - square * 9) // 2, square, games.sudoku)
    draw_words(page, top, board_x - mm(WORDS_GAP), games.search)


def draw_words(page: Page, top: int, right: int, search: WordSearch) -> None:
    strip, mm, left = page.strip, page.strip.mm, page.inner.x + page.strip.mm(WORDS_X)
    column = (right - left) // 2
    size = strip.pt(WORDS_PT)
    for i, (word, start) in enumerate(search.words):
        x = left + i // WORDS_PER_COLUMN * column
        y = round(top + mm(WORDS_BASE) + i % WORDS_PER_COLUMN * mm(WORDS_LEADING))
        strip.text(x, y, start, size, "headline")
        strip.text(x + mm(WORD_X), y, word.capitalize(), size)
