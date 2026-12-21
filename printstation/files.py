"""The uploaded files: each is kept under a random name, the folder never grows past its limit,
and it's emptied every night. The names people gave their files are never used or kept.
"""

from __future__ import annotations

import io
import re
import secrets
from pathlib import Path

from PIL import Image

ID = re.compile(r"[0-9a-f]{16}")         # a file's name, without its extension
PDF_START = b"%PDF-"
PICTURES = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp", "BMP": "bmp", "TIFF": "tiff",
            "HEIF": "heic", "AVIF": "avif"}   # HEIC: iPhone photos. AVIF: some Android phones
MB = 1024 * 1024


def keep(folder: Path, data: bytes, max_folder_mb: float) -> Path:
    """Save an upload. Raises ValueError if it isn't a PDF or a picture."""
    path = folder / f"{secrets.token_hex(8)}.{kind(data)}"
    folder.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    trim(folder, max_folder_mb, keep=path)
    return path


def kind(data: bytes) -> str:
    """The file's real type, from what's inside it (not its name)."""
    if data.startswith(PDF_START):
        return "pdf"
    try:
        with Image.open(io.BytesIO(data)) as picture:
            return PICTURES[picture.format]
    except Exception:
        raise ValueError("This isn't a picture or a PDF that can be printed.") from None


def find(folder: Path, file_id: str) -> Path:
    """An uploaded file, by its name. Raises KeyError if there's none."""
    if ID.fullmatch(file_id):
        for path in folder.glob(f"{file_id}.*"):
            return path
    raise KeyError(file_id)


def trim(folder: Path, max_folder_mb: float, keep: Path | None = None) -> None:
    """Delete the oldest files until the folder fits in its limit."""
    files = sorted(folder.iterdir(), key=lambda path: path.stat().st_mtime)
    size = sum(path.stat().st_size for path in files)
    for path in files:
        if size <= max_folder_mb * MB:
            break
        if path != keep:
            size -= path.stat().st_size
            path.unlink()


def clear(folder: Path) -> int:
    """Delete every uploaded file. Returns how many."""
    files = [path for path in folder.glob("*") if path.is_file()] if folder.exists() else []
    for path in files:
        path.unlink()
    return len(files)
