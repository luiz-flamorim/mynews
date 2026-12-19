"""The folded newspaper: a cover, a double page for each source, one for games, and a back cover.

    layout.py        the paper, its pages and how to draw on them
    inside.py        what the inside pages share: heading, page number, room for the stories
    cover.py         page 1
    spread.py        a source's double page
    games.py         the games' double page (sudoku.py and word_search.py)
    back.py          the last page
    pictures.py      photos in black and white dots
    fonts/, icons/   what the pages are drawn with

The pages lie side by side along the paper. Fold it like a W with the cover outside: pages 2 and 3
then face each other, 4 and 5 too, and the last page is on the back. Small ticks mark the folds.
"""

from __future__ import annotations

from datetime import date as Date

from mynews.config import Settings
from mynews.net import page_url
from mynews.paper import cover, spread
from mynews.paper.back import draw_back
from mynews.paper.games import draw_games, make_games
from mynews.paper.layout import Strip
from mynews.paper.pictures import printable_picture
from mynews.storage import top_stories

PAPER_IMAGE = "print/paper.png"          # inside the data folder: the newspaper last drawn


def build(settings: Settings, doc: dict) -> Strip:
    """A day's newspaper, unfolded."""
    day = long_date(doc["date"])
    spreads = spread.plan(settings, doc)
    games = make_games(settings, doc)
    covers, games_pages = 2, 2 if games else 0
    strip = Strip(settings, covers + sum(len(s.pages) for s in spreads) + games_pages)

    front, *inside, last = strip.pages
    cover.draw_cover(front, settings, doc, day)
    for source in spreads:
        spread.draw_spread(inside[:len(source.pages)], source, day)
        inside = inside[len(source.pages):]
    if games:
        draw_games(inside, settings, games)
    draw_back(last, settings, page_url(settings, doc["date"]), games)
    strip.mark_folds()
    return strip


def prepare_pictures(settings: Settings, doc: dict) -> tuple[int, int]:
    """Get every top story's picture ready, at each size it can be printed. Returns (ready, wanted)."""
    strip = Strip(settings, 1)
    sizes = [cover.picture_size(strip), spread.picture_size(strip)]
    urls = {story["image"] for source in doc["sources"] for story in top_stories(source) if story["image"]}
    # all([...]), not all(...): make every size, even after one fails
    ready = [all([printable_picture(settings, doc["date"], url, size) for size in sizes]) for url in urls]
    return sum(ready), len(urls)


def long_date(day: str) -> str:
    """"2026-12-19" -> "Saturday, 19 December 2026"."""
    date = Date.fromisoformat(day)
    return f"{date:%A}, {date.day} {date:%B} {date.year}"
