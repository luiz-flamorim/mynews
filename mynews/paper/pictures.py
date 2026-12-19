"""Story pictures: keep the original, and make a small black and white version for the printer.

For every picture, data/pictures/YYYY-MM-DD/ has:

    <id>-original.jpg      the photo as the paper published it (or .png, .webp, ...)
    <id>-173x142.png       the same, cropped to that many printer dots, in pure black and white

The collector makes both. Whatever is missing is made when the newspaper is drawn. The small ones
are made again when this file changes: to adjust the look, edit the values below and draw again.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from mynews.config import Settings
from mynews.models import short_id
from mynews.net import http_client
from mynews.storage import write_file

FOLDER = "pictures"                      # inside the data folder
BRIGHTNESS = 1.15                        # lighter than the photo: thermal paper prints dark
IGNORED_EXTREMES = 1                     # % of the darkest and lightest dots ignored by the contrast
DRAFT_SCALE = 2                          # big photos are read at about this many times the final size


def printable_picture(settings: Settings, day: str, url: str | None, size: tuple[int, int]) -> Image.Image | None:
    """A story's picture in black and white dots, at exactly this size.

    None if there's no picture or something fails: every page works without it.
    """
    if not url:
        return None
    folder, name = settings.data_dir / FOLDER / day, short_id(url)
    small = folder / f"{name}-{size[0]}x{size[1]}.png"
    try:
        if not small.exists() or small.stat().st_mtime < Path(__file__).stat().st_mtime:
            original = next(folder.glob(f"{name}-original.*"), None) or download(settings, url, folder, name)
            with Image.open(original) as photo:
                write_file(small, as_png(halftone(photo, size)))
        with Image.open(small) as dots:
            return dots.convert("1", dither=Image.Dither.NONE)
    except Exception:                    # the network, a broken image, a full disk...
        return None


def download(settings: Settings, url: str, folder: Path, name: str) -> Path:
    """Save the original, untouched. Raises if it isn't a picture."""
    with http_client(settings) as client:
        response = client.get(url)
        response.raise_for_status()
    with Image.open(io.BytesIO(response.content)) as photo:
        kind = "jpg" if photo.format == "JPEG" else photo.format.lower()
    path = folder / f"{name}-original.{kind}"
    write_file(path, response.content)
    return path


def halftone(photo: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Crop to this size, then turn the greys into black and white dots."""
    if photo.format == "JPEG":           # saves memory on the Raspberry Pi
        photo.draft("L", (size[0] * DRAFT_SCALE, size[1] * DRAFT_SCALE))
    grey = ImageOps.fit(photo.convert("L"), size, Image.Resampling.LANCZOS)
    grey = ImageOps.autocontrast(grey, cutoff=IGNORED_EXTREMES)
    return ImageEnhance.Brightness(grey).enhance(BRIGHTNESS).convert("1")


def as_png(image: Image.Image) -> bytes:
    png = io.BytesIO()
    image.save(png, "PNG")
    return png.getvalue()
