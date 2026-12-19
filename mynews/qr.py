"""Makes QR codes, ready to draw or print. It knows nothing about the rest of the project.

    python -m mynews.qr https://example.com/      # try it: shows the code in the terminal
"""

from __future__ import annotations

import io
import sys

import segno
from PIL import Image

CORRECTION = "m"                         # still readable with 15% of it damaged


def qr_code(text: str, width: int) -> Image.Image:
    """A black and white QR code up to `width` dots wide, with whole dots per square so every edge is sharp."""
    code = segno.make(text, error=CORRECTION, micro=False)
    squares, _ = code.symbol_size(border=0)
    png = io.BytesIO()
    code.save(png, kind="png", border=0, scale=max(1, width // squares))
    return Image.open(png).convert("1")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Use: python -m mynews.qr <web address>")
    segno.make(sys.argv[1], error=CORRECTION, micro=False).terminal(compact=True)
