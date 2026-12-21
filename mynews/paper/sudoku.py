"""Sudoku: always exactly one solution, at 7 levels. The newspaper uses level 1 on Monday up to 7 on Sunday.

To print a booklet of them, see mynews/sudoku.py.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from mynews.paper.inside import body
from mynews.paper.layout import Page, Strip

NUMBERS_GIVEN = (40, 38, 36, 34, 32, 30, 28)   # printed numbers at each level, 1 (easy) to 7 (hard)

# The design
DIGIT_SIZE = 0.72                        # of the square
THIN_LINE, THICK_LINE = 1, 4             # dots
SMALL_DIGIT_SIZE = 0.98                  # the solution on the back cover: bigger, no thin lines
SMALL_THIN_LINE, SMALL_THICK_LINE = 0, 1
DIGIT_MIDDLE = 0.33                      # from the middle of a digit down to its base, of its size

# A board is a list of 81 numbers, row by row. 0 = empty.
ALL_NUMBERS = range(1, 10)
SQUARES = range(81)
ROW = [i // 9 for i in SQUARES]
COLUMN = [i % 9 for i in SQUARES]
BLOCK = [i // 27 * 3 + i % 9 // 3 for i in SQUARES]


@dataclass
class Sudoku:
    puzzle: list[int]
    solution: list[int]


def make_sudoku(rng: random.Random, level: int) -> Sudoku:
    """Fill a board, then take numbers away while there's still only one solution. Level 1 (easy) to 7 (hard)."""
    _, solution = solve([0] * 81, rng)
    puzzle = solution[:]
    order = list(SQUARES)
    rng.shuffle(order)
    left = len(puzzle)
    for i in order:
        if left <= NUMBERS_GIVEN[level - 1]:
            break
        puzzle[i] = 0
        if solve(puzzle, limit=2)[0] == 1:
            left -= 1
        else:
            puzzle[i] = solution[i]
    return Sudoku(puzzle, solution)


def solve(board: list[int], rng: random.Random | None = None, limit: int = 1) -> tuple[int, list[int]]:
    """Count the solutions, up to `limit`. Returns (how many, the last one found).

    rng = try the numbers in random order, to get a different board each time.
    """
    board, found, count = board[:], [], 0
    # The numbers used in each row, column and block, as bits: 1 << 5 is set when there's a 5.
    rows, columns, blocks = [0] * 9, [0] * 9, [0] * 9

    def flip(i: int, number: int) -> None:
        """Mark a number as used around square i, or as free again."""
        bit = 1 << number
        rows[ROW[i]] ^= bit
        columns[COLUMN[i]] ^= bit
        blocks[BLOCK[i]] ^= bit

    def hardest_square() -> tuple[int, list[int]] | None:
        """The empty square with the fewest possible numbers, and those. None = the board is full."""
        best = None
        for i in SQUARES:
            if not board[i]:
                used = rows[ROW[i]] | columns[COLUMN[i]] | blocks[BLOCK[i]]
                options = [n for n in ALL_NUMBERS if not used >> n & 1]
                if best is None or len(options) < len(best[1]):
                    best = i, options
                    if len(options) < 2:
                        break
        return best

    def step() -> None:
        nonlocal found, count
        square = hardest_square()
        if square is None:
            found, count = board[:], count + 1
            return
        i, options = square
        if rng:
            rng.shuffle(options)
        for number in options:
            board[i] = number
            flip(i, number)
            step()
            flip(i, number)
            board[i] = 0
            if count >= limit:
                return

    for i, number in enumerate(board):
        if number:
            flip(i, number)
    step()
    return count, found


# --- Drawing ---

def draw_sudoku(page: Page, sudoku: Sudoku) -> None:
    """The puzzle, as big as the page allows."""
    room = body(page)
    square = room.h // 9
    x = room.x + (room.w - square * 9) // 2
    draw_board(page.strip, x, room.y, square, sudoku.puzzle, square * DIGIT_SIZE, THIN_LINE, THICK_LINE)


def draw_solution(strip: Strip, x: int, y: int, square: int, sudoku: Sudoku) -> None:
    """The solution, small."""
    draw_board(strip, x, y, square, sudoku.solution, square * SMALL_DIGIT_SIZE, SMALL_THIN_LINE, SMALL_THICK_LINE)


def draw_board(strip: Strip, x: int, y: int, square: int, board: list[int], size: float,
               thin: int, thick: int) -> None:
    length = square * 9 + 1
    for i in range(10):
        line = thick if i % 3 == 0 else thin
        start = i * square - line // 2
        if line:
            strip.draw.rectangle([x, y + start, x + length - 1, y + start + line - 1], fill=0)
            strip.draw.rectangle([x + start, y, x + start + line - 1, y + length - 1], fill=0)
    for i, number in enumerate(board):
        if number:
            middle_x = x + COLUMN[i] * square + square / 2 + 0.5
            middle_y = y + ROW[i] * square + square / 2
            strip.text(middle_x, round(middle_y + size * DIGIT_MIDDLE), str(number), size, "numerals", "ms")
