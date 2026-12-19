"""A source's double page: two facing pages (more only if its stories don't fit).

Every top story is there, in the editors' order, down the left page and then the right one. Up to
[spread] photos of them get a picture, picked at random among the choices that fit; the pick stays the
same all day. The type is as big as fits: the sizes in TYPE are tried from the biggest to the smallest.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from itertools import combinations

from PIL import Image

from mynews.config import Settings
from mynews.paper.inside import body, draw_frame
from mynews.paper.layout import THIN, Page, Strip
from mynews.paper.pictures import printable_picture
from mynews.storage import top_stories

# Sizes to try, in points: (first headline, other headlines, summary)
TYPE = ((15, 12, 8.5), (14, 11.5, 8), (13, 11, 8), (12, 10.5, 8), (12, 10, 7.5), (11, 9.5, 7.5), (10, 9, 7))
LEADING = 1.18                           # from one line to the next, of the type size
HEADLINE_ASCENT, SUMMARY_ASCENT = 0.85, 0.75   # from the top of a line down to its base, of the type size
HEADLINE_LINES, SUMMARY_LINES = 4, 6     # at most; longer ones end in "…"

# The design, in mm
GAP, GAP_MAX = 3.0, 7.0                  # between stories, with a thin line in the middle
SUMMARY_GAP = 0.8                        # between a headline and its summary
PICTURE_W, PICTURE_H = 21.6, 15.0
SUMMARY_X = 23.9                         # beside the picture


@dataclass
class Block:
    """One story, measured and ready to draw."""

    headline: list[str]
    headline_size: float
    summary: list[str]
    summary_size: float
    height: int
    picture: Image.Image | None = None   # filled in once the layout is decided


@dataclass
class Spread:
    """One source's pages: the stories on each one."""

    name: str
    pages: list[list[Block]]


def picture_size(strip: Strip) -> tuple[int, int]:
    return strip.mm(PICTURE_W), strip.mm(PICTURE_H)


# --- Deciding what goes where ---

def plan(settings: Settings, doc: dict) -> list[Spread]:
    """The spreads of every source that has stories."""
    page = Strip(settings, 1).pages[0]   # only to measure
    return [plan_source(page, settings, doc["date"], source) for source in doc["sources"] if top_stories(source)]


def plan_source(page: Page, settings: Settings, day: str, source: dict) -> Spread:
    stories = top_stories(source)
    candidates = [i for i, story in enumerate(stories) if story.get("image") and story["summary"]]
    random.Random(f"{day} {source['source_id']}").shuffle(candidates)   # the same order all day

    while True:
        pages, chosen = arrange(page, stories, candidates, settings.spread["photos"])
        pictures = {i: printable_picture(settings, day, stories[i]["image"], picture_size(page.strip))
                    for i in chosen}
        broken = [i for i, picture in pictures.items() if picture is None]
        if not broken:
            break
        candidates = [i for i in candidates if i not in broken]   # arrange them again without those
    for i, block in enumerate(block for blocks in pages for block in blocks):
        block.picture = pictures.get(i)
    return Spread(source["source_name"], pages)


def arrange(page: Page, stories: list[dict], candidates: list[int],
            photos: int) -> tuple[list[list[Block]], tuple[int, ...]]:
    """The fewest pages that hold every story; then as many pictures, then as big a type, as fits.

    Returns the stories on each page, and which stories get a picture.
    """
    room, gap = body(page).h, page.strip.mm(GAP)
    for spreads in range(1, len(stories) + 1):
        for count in range(min(photos, len(candidates)), -1, -1):
            for sizes in TYPE:
                plain = [measure(page, story, i == 0, sizes, False) for i, story in enumerate(stories)]
                with_picture = {i: measure(page, stories[i], i == 0, sizes, True) for i in candidates if count}
                for chosen in combinations(candidates, count):
                    blocks = [with_picture[i] if i in chosen else block for i, block in enumerate(plain)]
                    pages = share_out(blocks, spreads * 2, room, gap)
                    if pages:
                        return pages, chosen
    raise ValueError("a story is too long for a page")   # can't happen: the lines per story are limited


def measure(page: Page, story: dict, first: bool, sizes: tuple[float, float, float], has_picture: bool) -> Block:
    strip, mm, width = page.strip, page.strip.mm, page.inner.w
    headline_size, summary_size = strip.pt(sizes[0] if first else sizes[1]), strip.pt(sizes[2])
    headline, _ = strip.wrap(story["title"], headline_size, "headline", width, HEADLINE_LINES)
    beside = width - mm(SUMMARY_X) if has_picture else width
    summary, _ = strip.wrap(story["summary"], summary_size, "text", beside, SUMMARY_LINES)
    below = max(text_height(summary, summary_size), mm(PICTURE_H) if has_picture else 0)
    height = text_height(headline, headline_size) + (mm(SUMMARY_GAP) + below if below else 0)
    return Block(headline, headline_size, summary, summary_size, height)


def text_height(lines: list[str], size: float) -> int:
    return round(len(lines) * size * LEADING)


def share_out(blocks: list[Block], pages: int, room: int, gap: int) -> list[list[Block]] | None:
    """Split the stories over the pages, in order and as evenly as possible. None if they don't fit."""
    low, high = max(block.height for block in blocks), room
    if low > room or len(fill(blocks, room, gap)) > pages:
        return None
    while low < high:                    # find the lowest height that still needs no more pages
        middle = (low + high) // 2
        if len(fill(blocks, middle, gap)) <= pages:
            high = middle
        else:
            low = middle + 1
    result = fill(blocks, low, gap)
    return result + [[] for _ in range(pages - len(result))]


def fill(blocks: list[Block], limit: int, gap: int) -> list[list[Block]]:
    """Put the stories on pages this high, one after the other."""
    pages: list[list[Block]] = [[]]
    used = 0
    for block in blocks:
        if pages[-1] and used + gap + block.height > limit:
            pages.append([])
        used = used + gap + block.height if pages[-1] else block.height
        pages[-1].append(block)
    return pages


# --- Drawing ---

def draw_spread(pages: list[Page], spread: Spread, date: str) -> None:
    for i, (page, blocks) in enumerate(zip(pages, spread.pages)):
        if i % 2 == 0:
            draw_frame(page, heading=spread.name)
        else:
            draw_frame(page, date=date)
        draw_stories(page, blocks)


def draw_stories(page: Page, blocks: list[Block]) -> None:
    """The stories down the page, sharing the free space between them."""
    strip, room = page.strip, body(page)
    free = room.h - sum(block.height for block in blocks)
    gap = min(strip.mm(GAP_MAX), math.floor(free / max(1, len(blocks) - 1)))
    y = room.y
    for i, block in enumerate(blocks):
        if i:
            strip.rule(room.x, y + gap // 2, room.w, THIN)
            y += gap
        draw_block(strip, room.x, y, block)
        y += block.height


def draw_block(strip: Strip, x: int, y: int, block: Block) -> None:
    size = block.headline_size
    strip.lines(x, y + size * HEADLINE_ASCENT, block.headline, size, size * LEADING, "headline")
    y += text_height(block.headline, size) + strip.mm(SUMMARY_GAP)
    if block.picture:
        strip.paste(block.picture, x, y)
        x += strip.mm(SUMMARY_X)
    size = block.summary_size
    strip.lines(x, y + size * SUMMARY_ASCENT, block.summary, size, size * LEADING)
