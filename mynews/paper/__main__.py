"""Draw a day's newspaper from the saved news, and print it.

    python -m mynews.paper                      # draw the newest day: data/print/paper.png
    python -m mynews.paper --print              # draw it and print it
    python -m mynews.paper --date 2026-12-19    # another day (works with --print too)
    python -m mynews.preview                    # see it in the browser instead
"""

from __future__ import annotations

import argparse

from mynews.config import load_settings
from mynews.paper import PAPER_NAME, build
from mynews.paper.output import save, send_to_printer
from mynews.storage import load_day, top_stories


def main() -> None:
    parser = argparse.ArgumentParser(prog="mynews.paper", description="Draw or print the newspaper.")
    parser.add_argument("--print", action="store_true", help="print it too")
    parser.add_argument("--date", help="the day, YYYY-MM-DD (default: the newest)")
    args = parser.parse_args()

    settings = load_settings()
    doc = load_day(settings.data_dir, args.date)
    strip = build(settings, doc)
    save(settings, strip, PAPER_NAME)
    if args.print:
        if not any(top_stories(source) for source in doc["sources"]):
            raise SystemExit("No news for this day, so nothing was printed. Collect it with: python -m mynews")
        send_to_printer(settings, strip)


if __name__ == "__main__":
    main()
