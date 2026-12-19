"""Word search: words from the printed headlines, only across and down, without accents.

The words aren't listed: a note tells the reader to look for them in the headlines.
"""

from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass

from mynews.paper.inside import body
from mynews.paper.layout import MEDIUM, Page
from mynews.storage import top_stories

COLUMNS, ROWS = 13, 10                   # letters
WORDS, FEWEST_WORDS = 9, 3               # how many we want; with fewer than 3 there's no game
SHORTEST_WORD, LONGEST_WORD = 5, ROWS    # letters
TRIES = 2000                             # ways of hiding the words to try before giving up
FILLERS = "ABCDEFGHIJLMNOPQRSTUVZ"       # for the gaps: the usual letters in English and Portuguese
ACROSS, DOWN = (1, 0), (0, 1)            # (columns, rows) to the next letter

# The design, in mm and points
SQUARE = 4.4
SIDE, TOP = 3.4, 2.4                     # room for the 1, 2, 3... and the A, B, C...
LETTER_PT, LABEL_PT = 10, 5.5
LABEL_GAP_X, LABEL_GAP_Y = 1.0, 0.8
LETTER_MIDDLE = 0.33                     # from the middle of a letter down to its base, of its size
NOTE_BASE, NOTE_PT, NOTE_LEADING, NOTE_LINES = 4.6, 8, 9.6, 3

WORD = re.compile(r"[^\W\d_]+")
PLAIN_WORD = re.compile("[A-Z]+")
SENTENCE_ENDS = ("", ".", "!", "?", ":")
QUOTES = " '\"“‘"

# Common words (5 letters or more) that would make dull answers.
DULL = set("""
    about after again against already among another around because before being below between could
    doing during every first found happen happened happening having heard later least makes making
    might months never other others people revealed reveals right saying several should since still
    taken tells their there these things think those three through today towards under until weeks
    where which while whole whose within without would years

    agora ainda algum alguma antes aquela aquele assim através contra deles depois desde devem disse
    dizem durante enquanto entre estão fazer foram melhor menos mesmo muito nesta neste novas novos
    outra outras outro outros parte pelas pelos podem porque quando quanto quarto quase segundo
    seria sobre também teria todas todos vejam
""".split())

Square = tuple[int, int]                 # (column, row), from 0


@dataclass
class WordSearch:
    grid: list[str]                      # ROWS strings of COLUMNS letters
    words: list[tuple[str, str]]         # (the word in capitals, where it starts: "A1"), in A-Z order


def make_search(rng: random.Random, doc: dict) -> WordSearch | None:
    """Hide words from the day's headlines. None if there aren't enough."""
    words = pick_words(rng, doc)
    if len(words) < FEWEST_WORDS:
        return None
    for _ in range(TRIES):
        search = hide(rng, words)
        if search:
            return search
    return None


def plain(word: str) -> str:
    """Capitals without accents: "Açaí" -> "ACAI"."""
    return "".join(c for c in unicodedata.normalize("NFD", word.upper()) if not unicodedata.combining(c))


# --- Choosing the words ---

def pick_words(rng: random.Random, doc: dict) -> list[str]:
    """One word per headline in turn: names first, then the longest words."""
    headlines = [words_in(rng, story["title"]) for source in doc["sources"] for story in top_stories(source)]
    rng.shuffle(headlines)
    chosen: list[str] = []
    while len(chosen) < WORDS and any(headlines):
        for options in headlines:
            while options and len(chosen) < WORDS:
                word = options.pop(0)
                # No word inside another one, or it would be there twice.
                if not any(plain(word) in plain(w) or plain(w) in plain(word) for w in chosen):
                    chosen.append(word)
                    break
    return chosen


def words_in(rng: random.Random, headline: str) -> list[str]:
    """The good words of a headline, the best ones first."""
    names, others = set(), set()
    for match in WORD.finditer(headline):
        word = match.group()
        if (not SHORTEST_WORD <= len(word) <= LONGEST_WORD or word.lower() in DULL
                or not PLAIN_WORD.fullmatch(plain(word))):
            continue
        # A capital letter means a name, unless the word starts a sentence.
        starts_sentence = headline[:match.start()].rstrip(QUOTES)[-1:] in SENTENCE_ENDS
        (names if word[0].isupper() and not starts_sentence else others).add(word.upper())
    names, others = sorted(names), sorted(others - names)   # a set has no fixed order
    rng.shuffle(names)
    rng.shuffle(others)
    return names + sorted(others, key=len, reverse=True)


# --- Hiding them ---

def hide(rng: random.Random, words: list[str]) -> WordSearch | None:
    """One try. None if a word didn't fit, they nearly all go the same way, or one is there twice."""
    letters: dict[Square, str] = {}
    starts: dict[str, str] = {}
    down = 0
    for word in sorted(words, key=len, reverse=True):
        spots = free_spots(letters, plain(word))
        if not spots:
            return None
        squares, direction = rng.choice(spots)
        letters.update(zip(squares, plain(word)))
        x, y = squares[0]
        starts[word] = f"{column_name(x)}{y + 1}"
        down += direction == DOWN
    if not len(words) // 3 <= down <= len(words) - len(words) // 3:
        return None
    grid = ["".join(letters.get((x, y)) or rng.choice(FILLERS) for x in range(COLUMNS)) for y in range(ROWS)]
    if any(times_in(grid, plain(word)) != 1 for word in words):
        return None
    return WordSearch(grid, [(word, starts[word]) for word in sorted(words, key=plain)])


def free_spots(letters: dict[Square, str], word: str) -> list[tuple[list[Square], Square]]:
    """Everywhere the word fits: (its squares, its direction). It may cross words with the same letter."""
    spots = []
    last = len(word) - 1
    for dx, dy in (ACROSS, DOWN):
        for x in range(COLUMNS - dx * last):
            for y in range(ROWS - dy * last):
                squares = [(x + dx * i, y + dy * i) for i in range(len(word))]
                if all(letters.get(square, letter) == letter for square, letter in zip(squares, word)):
                    spots.append((squares, (dx, dy)))
    return spots


def times_in(grid: list[str], word: str) -> int:
    """How many times the word is there, across and down."""
    lines = grid + ["".join(column) for column in zip(*grid)]
    return sum(line.startswith(word, i) for line in lines for i in range(len(line)))


def column_name(x: int) -> str:
    return chr(ord("A") + x)


# --- Drawing ---

def draw_search(page: Page, search: WordSearch, note: str) -> None:
    """The letters, with A, B, C... and 1, 2, 3... around them for the answers, and the note below."""
    strip, mm, pt, room = page.strip, page.strip.mm, page.strip.pt, body(page)
    square, label, letter = mm(SQUARE), pt(LABEL_PT), pt(LETTER_PT)
    x = room.x + (room.w - square * COLUMNS - mm(SIDE)) // 2 + mm(SIDE)
    y = room.y + mm(TOP)
    columns = [x + i * square + square // 2 for i in range(COLUMNS)]
    for i, middle in enumerate(columns):
        strip.text(middle, y - mm(LABEL_GAP_Y), column_name(i), label, anchor="ms")
    for row, letters in enumerate(search.grid):
        middle = y + row * square + square // 2
        strip.text(x - mm(LABEL_GAP_X), round(middle + label * LETTER_MIDDLE), str(row + 1), label, "numerals", "rs")
        for column, character in zip(columns, letters):
            strip.text(column, round(middle + letter * LETTER_MIDDLE), character, letter, anchor="ms")
    bottom = y + ROWS * square
    strip.draw.rectangle([x, y, x + COLUMNS * square, bottom], outline=0, width=MEDIUM)

    text = note.replace("{count}", str(len(search.words)))
    lines, _ = strip.wrap(text, pt(NOTE_PT), "text", room.w, NOTE_LINES)
    strip.lines(room.x, bottom + mm(NOTE_BASE), lines, pt(NOTE_PT), pt(NOTE_LEADING))
