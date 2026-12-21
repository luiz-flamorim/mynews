"""What every printout does at the end: save the pages as an image, and send them to the printer."""

from __future__ import annotations

from mynews.config import PROJECT_ROOT, Settings
from mynews.paper.layout import Strip, for_printer
from printstation.printer import PrinterError, Receipt, ThermalPrinter

FOLDER = "print"                         # inside the data folder


def save(settings: Settings, strip: Strip, name: str) -> None:
    """Save the pages as data/print/<name>.png, and say how much paper they take."""
    path = settings.data_dir / FOLDER / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    strip.image.save(path)
    length = len(strip.pages) * settings.layout["page_mm"] / 10
    print(f"{len(strip.pages)} pages, {length:g} cm of paper: {path.relative_to(PROJECT_ROOT)}")


def send_to_printer(settings: Settings, strip: Strip) -> None:
    options = {**settings.printer, "cache_dir": PROJECT_ROOT / settings.printer["cache_dir"]}
    try:
        ThermalPrinter(**options).print(Receipt().image(for_printer(strip.image)).cut())
    except PrinterError as exc:
        raise SystemExit(f"error: {exc}") from None
    print("Sent to the printer.")
