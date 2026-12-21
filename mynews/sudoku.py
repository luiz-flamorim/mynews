"""A booklet of Sudokus, one per page, with the answers on the last page(s).

    python -m mynews.sudoku                       # 4 Sudokus: data/print/sudoku.png
    python -m mynews.sudoku --count 10 --print    # 10, and print them
    python -m mynews.sudoku --level 7             # 1 = easy (the newspaper's Monday) to 7 = hard (Sunday)
    python -m mynews.sudoku --seed 42             # the same booklet again (the seed is shown each time)

Fold it like the newspaper. Titles come from [games] sudoku_title and [back] answers_title in the settings.
"""

from __future__ import annotations

import argparse
import math
import random

from mynews.config import load_settings
from mynews.paper.inside import body, draw_frame
from mynews.paper.layout import MEDIUM, Page, Strip
from mynews.paper.output import save, send_to_printer
from mynews.paper.sudoku import NUMBERS_GIVEN, Sudoku, draw_board, draw_sudoku, make_sudoku

NAME = "sudoku"                          # data/print/sudoku.png
COUNT, LEVEL = 4, 4                      # defaults
LEVELS = range(1, len(NUMBERS_GIVEN) + 1)

# The answers page, in mm and points: a grid of small solved boards, each with its number above it
ANSWERS_ACROSS, ANSWERS_DOWN = 2, 2
ANSWER_GAP = 4.0                         # between boards
LABEL_PT, LABEL_GAP = 7, 1.0             # the number over each board
DIGIT_SIZE = 0.72                        # of a square


def main() -> None:
    parser = argparse.ArgumentParser(prog="mynews.sudoku", description="Print a booklet of Sudokus.")
    parser.add_argument("--count", type=int, default=COUNT, help=f"how many (default {COUNT})")
    parser.add_argument("--level", type=int, default=LEVEL, choices=LEVELS, help=f"1 = easy to 7 = hard (default {LEVEL})")
    parser.add_argument("--seed", type=int, help="make the same booklet again")
    parser.add_argument("--print", action="store_true", help="print it too")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be 1 or more")

    seed = args.seed if args.seed is not None else random.randrange(10**6)
    rng = random.Random(seed)
    sudokus = [make_sudoku(rng, args.level) for _ in range(args.count)]

    settings = load_settings()
    per_page = ANSWERS_ACROSS * ANSWERS_DOWN
    strip = Strip(settings, len(sudokus) + math.ceil(len(sudokus) / per_page))
    title = settings.games["sudoku_title"]
    for number, (page, sudoku) in enumerate(zip(strip.pages, sudokus), start=1):
        draw_frame(page, heading=f"{title} {number}")
        draw_sudoku(page, sudoku)
    for i, page in enumerate(strip.pages[len(sudokus):]):
        first = i * per_page
        draw_answers(page, settings.back["answers_title"], sudokus[first:first + per_page], first + 1)

    save(settings, strip, NAME)
    print(f"Level {args.level}, seed {seed} (to make it again: --seed {seed})")
    if args.print:
        send_to_printer(settings, strip)


def draw_answers(page: Page, title: str, sudokus: list[Sudoku], first_number: int) -> None:
    """Small solved boards in a grid, each under its number."""
    strip, mm, room = page.strip, page.strip.mm, body(page)
    draw_frame(page, heading=title)
    label = strip.pt(LABEL_PT)
    slot_w = (room.w - mm(ANSWER_GAP) * (ANSWERS_ACROSS - 1)) // ANSWERS_ACROSS
    slot_h = (room.h - mm(ANSWER_GAP) * (ANSWERS_DOWN - 1)) // ANSWERS_DOWN
    square = min(slot_w, slot_h - round(label) - mm(LABEL_GAP)) // 9
    for i, sudoku in enumerate(sudokus):
        x = room.x + i % ANSWERS_ACROSS * (slot_w + mm(ANSWER_GAP)) + (slot_w - square * 9) // 2
        y = room.y + i // ANSWERS_ACROSS * (slot_h + mm(ANSWER_GAP))
        strip.text(x, y + label, str(first_number + i), label, "headline")
        top = y + round(label) + mm(LABEL_GAP)
        draw_board(strip, x, top, square, sudoku.solution, square * DIGIT_SIZE, 1, MEDIUM)


if __name__ == "__main__":
    main()
