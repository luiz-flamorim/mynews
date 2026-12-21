"""The games' double page: a Sudoku on the left, a word search from the day's news on the right.

Both are made here, offline, and are the same all day (the date is the seed), so a reprint matches.
The answers are on the back cover.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date as Date

from mynews.config import Settings
from mynews.paper.inside import draw_frame
from mynews.paper.layout import Page
from mynews.paper.sudoku import Sudoku, draw_sudoku, make_sudoku
from mynews.paper.word_search import WordSearch, draw_search, make_search


@dataclass
class Games:
    sudoku: Sudoku
    search: WordSearch


def make_games(settings: Settings, doc: dict) -> Games | None:
    """The day's games. None if they're off, or there isn't enough news for a word search."""
    if not settings.games["enabled"]:
        return None
    rng = random.Random(f"games {doc['date']}")
    sudoku = make_sudoku(rng, Date.fromisoformat(doc["date"]).isoweekday())   # Monday = level 1
    search = make_search(rng, doc)
    return Games(sudoku, search) if search else None


def draw_games(pages: list[Page], settings: Settings, games: Games) -> None:
    left, right = pages
    draw_frame(left, heading=settings.games["sudoku_title"])
    draw_sudoku(left, games.sudoku)
    draw_frame(right, heading=settings.games["words_title"])
    draw_search(right, games.search, settings.games["words_note"])
