"""The unfolded paper: pages side by side on one black and white image, and how to draw on it.

Pages are drawn upright. for_printer() turns the paper 90 degrees, so page 1 comes out first.

Positions and sizes are in printer dots. strip.mm() and strip.pt() turn millimetres and type points
into dots. page.inner is the space inside a page's margins: every design starts from there.

The paper is wider (paper_mm) than what the printer reaches (paper_dots), so a little along both
edges always stays blank. Margins are measured from the edge of the paper.

Fonts have roles, set in [fonts]: "headline", "text" and "numerals" (figures that stand alone, like
the temperature). Icons are Tabler SVGs (MIT, https://tabler.io/icons) in icons/. Nothing has to be
installed on the computer.
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import resvg_py
from PIL import Image, ImageDraw, ImageFont

from mynews.config import PROJECT_ROOT, Settings

ICONS = Path(__file__).with_name("icons")
ICON_GRID, ICON_STROKE = 24, 'stroke-width="2"'    # how Tabler draws: a 24 x 24 square, lines 2 wide

MM_PER_POINT = 25.4 / 72
BLACK, WHITE = 0, 1
THIN, MEDIUM, THICK = 1, 2, 3            # lines, in dots
FOLD_TICK = 1.5                          # mm
ELLIPSIS = "…"


@dataclass
class Box:
    """A rectangle, in dots."""

    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h


@dataclass
class Page:
    strip: Strip
    number: int                          # 1 = the cover
    inner: Box                           # the space inside the margins


class Strip:
    """The unfolded pages, side by side."""

    def __init__(self, settings: Settings, pages: int):
        size = settings.layout
        self.dots_per_mm = size["dots_per_mm"]
        self.fonts = settings.fonts
        self.page_width, self.height = self.mm(size["page_mm"]), size["paper_dots"]
        self.image = Image.new("1", (self.page_width * pages, self.height), WHITE)
        self.draw = ImageDraw.Draw(self.image)

        side = self.mm(size["margin_mm"])
        unreachable = round((size["paper_mm"] * self.dots_per_mm - self.height) / 2)
        top = max(0, side - unreachable)   # part of this margin is paper the printer can't reach
        self.pages = [Page(self, i + 1, Box(i * self.page_width + side, top,
                                            self.page_width - 2 * side, self.height - 2 * top))
                      for i in range(pages)]

    # --- Measures ---

    def mm(self, millimetres: float) -> int:
        return round(millimetres * self.dots_per_mm)

    def pt(self, points: float) -> float:
        return points * MM_PER_POINT * self.dots_per_mm

    def font(self, size: float, role: str) -> ImageFont.FreeTypeFont:
        return load_font(PROJECT_ROOT / self.fonts[role], size)

    def width(self, text: str, size: float, role: str) -> float:
        return self.font(size, role).getlength(text)

    def fit_size(self, text: str, size: float, role: str, width: int) -> float:
        """The biggest size, up to this one, at which the text fits on one line."""
        while self.width(text, size, role) > width:
            size -= 1
        return size

    def wrap(self, text: str, size: float, role: str, width: int, max_lines: int) -> tuple[list[str], bool]:
        """(lines, whole): whole = all of it fits. If not, the last line ends in "…"."""
        lines: list[str] = []
        for word in text.split():
            if lines and self.width(f"{lines[-1]} {word}", size, role) <= width:
                lines[-1] += f" {word}"
            else:
                lines.append(word)
        if len(lines) <= max_lines:
            return lines, all(self.width(line, size, role) <= width for line in lines)
        lines = lines[:max_lines]
        last = lines[-1].split()
        while len(last) > 1 and self.width(" ".join(last) + ELLIPSIS, size, role) > width:
            last.pop()
        lines[-1] = " ".join(last).rstrip(".,;:") + ELLIPSIS
        return lines, False

    # --- Drawing ---

    def text(self, x: float, y: float, text: str, size: float, role: str = "text", anchor: str = "ls") -> None:
        """anchor: l, m or r = x is the left, middle or right; s = y is the baseline."""
        self.draw.text((x, y), text, font=self.font(size, role), fill=BLACK, anchor=anchor)

    def lines(self, x: int, y: float, lines: list[str], size: float, leading: float, role: str = "text") -> None:
        """Lines of text. y = the first baseline, leading = from one baseline to the next."""
        for i, line in enumerate(lines):
            self.text(x, round(y + i * leading), line, size, role)

    def rule(self, x: int, y: int, length: int, thickness: int) -> None:
        self.draw.rectangle([x, y, x + length - 1, y + thickness - 1], fill=BLACK)

    def paste(self, picture: Image.Image, x: int, y: int) -> None:
        self.image.paste(picture, (x, y))

    def svg(self, svg: str, x: int, y: int, width: int) -> None:
        """A drawing in pure black, without dots for the greys, so its edges stay sharp."""
        png = resvg_py.svg_to_bytes(svg_string=svg, width=width, background="#ffffff", skip_system_fonts=True)
        art = Image.open(io.BytesIO(bytes(png))).convert("L")
        self.image.paste(BLACK, (x, y), art.point(lambda grey: 255 if grey < 128 else 0))

    def drawing(self, file: str, x: int, y: int, width: int) -> bool:
        """An SVG file named in the settings. False if there's none: a bad file never stops the print."""
        if not file:
            return False
        try:
            self.svg((PROJECT_ROOT / file).read_text(encoding="utf-8"), x, y, width)
        except (OSError, ValueError) as problem:
            print(f"warning: can't use the drawing {file} ({type(problem).__name__}): left out", file=sys.stderr)
            return False
        return True

    def icon(self, name: str, x: int, y: int, size: int, stroke: int) -> None:
        """A Tabler icon with lines exactly `stroke` dots thick."""
        svg = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
        svg = svg.replace(ICON_STROKE, f'stroke-width="{stroke * ICON_GRID / size}"')
        self.svg(svg.replace("currentColor", "#000"), x, y, size)

    def mark_folds(self) -> None:
        """A small tick on both edges of the paper at every fold."""
        tick = self.mm(FOLD_TICK)
        for page in self.pages[1:]:
            x = (page.number - 1) * self.page_width
            self.draw.rectangle([x - 1, 0, x, tick], fill=BLACK)
            self.draw.rectangle([x - 1, self.height - 1 - tick, x, self.height - 1], fill=BLACK)


@cache
def load_font(path: Path, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def for_printer(image: Image.Image) -> Image.Image:
    """Turn the paper 90 degrees, so page 1 comes out of the printer first."""
    return image.rotate(-90, expand=True)
