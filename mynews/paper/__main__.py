"""Draw a day's newspaper from the saved news, and print it.

    python -m mynews.paper                      # draw the newest day: data/print/paper.png
    python -m mynews.paper --print              # draw it and print it
    python -m mynews.paper --date 2026-12-19    # another day (works with --print too)
    python -m mynews.preview                    # see it in the browser instead
"""

from __future__ import annotations

import argparse

from mynews.config import PROJECT_ROOT, Settings, load_settings
from mynews.paper import PAPER_IMAGE, build
from mynews.paper.layout import Strip, for_printer
from mynews.printer import PrinterError, Receipt, ThermalPrinter
from mynews.storage import load_day


def main() -> None:
    parser = argparse.ArgumentParser(prog="mynews.paper", description="Draw or print the newspaper.")
    parser.add_argument("--print", action="store_true", help="print it too")
    parser.add_argument("--date", help="the day, YYYY-MM-DD (default: the newest)")
    args = parser.parse_args()

    settings = load_settings()
    strip = build(settings, load_day(settings.data_dir, args.date))
    path = settings.data_dir / PAPER_IMAGE
    path.parent.mkdir(parents=True, exist_ok=True)
    strip.image.save(path)
    length = len(strip.pages) * settings.layout["page_mm"] / 10
    print(f"{len(strip.pages)} pages, {length:g} cm of paper: {path.relative_to(PROJECT_ROOT)}")
    if args.print:
        send_to_printer(settings, strip)
        print("Sent to the printer.")


def send_to_printer(settings: Settings, strip: Strip) -> None:
    options = {**settings.printer, "cache_dir": PROJECT_ROOT / settings.printer["cache_dir"]}
    try:
        ThermalPrinter(**options).print(Receipt().image(for_printer(strip.image)).cut())
    except PrinterError as exc:
        raise SystemExit(f"error: {exc}") from None


if __name__ == "__main__":
    main()
