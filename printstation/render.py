"""A photo or a PDF turned into black and white dots for the printer, with the options from the page."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

WIDTHS = range(10, 101, 5)               # % of the paper's printable width
TURNS = (0, 90, 180, 270)                # degrees, clockwise
STYLES = ("photo", "text")               # photo = greys as dots; text = sharp black and white
LIGHTNESS = range(-2, 3)                 # darker ... lighter
COPIES = range(1, 6)
LIGHTNESS_STEP = 0.15                    # brightness per step
THRESHOLD = 128                          # "text": greys darker than this print black
IGNORED_EXTREMES = 1                     # "photo": % of the darkest and lightest dots ignored by the contrast
POINTS_PER_INCH = 72                     # a PDF's unit
PAGES = re.compile(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?")


@dataclass
class Options:
    width: int = WIDTHS[-1]
    turn: int = TURNS[0]
    style: str = STYLES[0]
    lightness: int = 0
    pages: str = ""                      # "" = all; or e.g. "1-3, 5"
    copies: int = COPIES[0]

    @classmethod
    def read(cls, values: dict) -> Options:
        """Options from the page. Raises ValueError on anything unexpected."""
        options = cls(**{key: type(getattr(cls, key))(value) for key, value in values.items()
                         if key in cls.__dataclass_fields__})
        if (options.width not in WIDTHS or options.turn not in TURNS or options.style not in STYLES
                or options.lightness not in LIGHTNESS or options.copies not in COPIES):
            raise ValueError("Unexpected option.")
        return options


def page_count(path: Path) -> int:
    if path.suffix != ".pdf":
        return 1
    import pypdfium2                     # only when there's a PDF: it's the biggest library here
    with pypdfium2.PdfDocument(path) as pdf:
        return len(pdf)


def render(path: Path, options: Options, paper_dots: int) -> list[Image.Image]:
    """The chosen pages, each as wide as the paper, in black and white dots."""
    width = paper_dots * options.width // 100
    pages = pdf_pages(path, options, width) if path.suffix == ".pdf" else [picture(path, options, width)]
    return [on_paper(dots(page, options), paper_dots) for page in pages]


def picture(path: Path, options: Options, width: int) -> Image.Image:
    with Image.open(path) as photo:
        if photo.format == "JPEG":       # big photos are read smaller: saves memory on the Pi
            photo.draft("RGB", (width * 2, width * 2))
        photo = ImageOps.exif_transpose(photo)
        grey = Image.new("L", photo.size, 255)
        grey.paste(photo.convert("LA"), mask=photo.convert("LA").getchannel("A"))
    grey = grey.rotate(-options.turn, expand=True)
    return grey.resize((width, max(1, round(grey.height * width / grey.width))), Image.Resampling.LANCZOS)


def pdf_pages(path: Path, options: Options, width: int) -> list[Image.Image]:
    import pypdfium2
    pages = []
    with pypdfium2.PdfDocument(path) as pdf:
        for number in chosen_pages(options.pages, len(pdf)):
            page = pdf[number - 1]
            across = page.get_width() if options.turn in (0, 180) else page.get_height()
            grey = page.render(scale=width / across, grayscale=True).to_pil().convert("L")
            pages.append(grey.rotate(-options.turn, expand=True))
    return pages


def chosen_pages(text: str, count: int) -> list[int]:
    """"1-3, 5" -> [1, 2, 3, 5]. Empty = every page. Raises ValueError if it makes no sense."""
    if not text.strip():
        return list(range(1, count + 1))
    pages = []
    for part in text.split(","):
        match = PAGES.fullmatch(part)
        first, last = (int(match[1]), int(match[2] or match[1])) if match else (0, 0)
        if not 1 <= first <= last <= count:
            raise ValueError(f"Pages must be between 1 and {count}, e.g. 1-3, 5.")
        pages += range(first, last + 1)
    return pages


def dots(grey: Image.Image, options: Options) -> Image.Image:
    grey = ImageEnhance.Brightness(grey).enhance(1 + options.lightness * LIGHTNESS_STEP)
    if options.style == "text":
        return grey.point(lambda value: 255 if value >= THRESHOLD else 0).convert("1", dither=Image.Dither.NONE)
    return ImageOps.autocontrast(grey, cutoff=IGNORED_EXTREMES).convert("1")


def on_paper(image: Image.Image, paper_dots: int) -> Image.Image:
    """Centred on a strip as wide as the paper."""
    paper = Image.new("1", (paper_dots, image.height), 1)
    paper.paste(image, ((paper_dots - image.width) // 2, 0))
    return paper


def stacked(pages: list[Image.Image]) -> Image.Image:
    """The pages one under the other, as they come out of the printer, for the preview."""
    image = Image.new("1", (pages[0].width, sum(page.height for page in pages)), 1)
    y = 0
    for page in pages:
        image.paste(page, (0, y))
        y += page.height
    return image
