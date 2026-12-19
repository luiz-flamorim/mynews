"""Collect the day's news, weather and pictures into data/.

    python -m mynews                    # every source that's on
    python -m mynews --source my_paper  # only this source, even if it's off (repeat for more)
    python -m mynews --list             # show the sources and sections, on or off
    python -m mynews --stdout           # show the news instead of saving it
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from mynews import weather
from mynews.config import Settings, SourceConfig, load_settings, load_sources
from mynews.models import SourceResult
from mynews.net import http_client
from mynews.paper import prepare_pictures
from mynews.scrapers import find_scraper
from mynews.storage import build_document, save_document

NO_SOURCES = ("No sources yet. Copy the template into config/sources/, e.g.:\n"
              "  cp config/examples/sources/example_paper.toml config/sources/my_paper.toml")


def main() -> int:
    parser = argparse.ArgumentParser(prog="mynews", description="Collect the day's news.")
    parser.add_argument("--source", action="append", help="collect only this source (repeat for more)")
    parser.add_argument("--list", action="store_true", help="show the sources and sections")
    parser.add_argument("--stdout", action="store_true", help="show the news instead of saving it")
    parser.add_argument("-v", "--verbose", action="store_true", help="show more details")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")

    settings, sources = load_settings(), load_sources()
    if not sources:
        raise SystemExit(NO_SOURCES)
    if args.list:
        for source in sources:
            show(source, settings)
        return 0

    unknown = set(args.source or []) - {source.id for source in sources}
    if unknown:
        parser.error(f"unknown source: {', '.join(sorted(unknown))}")
    chosen = [s for s in sources if (s.id in args.source if args.source else s.enabled)]

    with http_client(settings) as client:
        results = [find_scraper(source.id)(source, settings, client).run() for source in chosen]
        today, weather_error = weather.collect(settings, client)
    if weather_error:
        print(f"warning: {weather_error}", file=sys.stderr)

    document = build_document(results, today, weather_error)
    if args.stdout:
        print(json.dumps(document, ensure_ascii=False, indent=2))
    else:
        save(settings, document, results)
    return 1 if any(result.status == "failed" for result in results) else 0


def save(settings: Settings, document: dict, results: list[SourceResult]) -> None:
    path = save_document(settings.data_dir, document)
    for result in results:
        top = sum(article.top for article in result.articles)
        print(f"{result.source_name}: top {top} + {len(result.articles) - top} more ({result.status})")
    ready, wanted = prepare_pictures(settings, document)
    print(f"Pictures ready to print: {ready} of {wanted}")
    print(f"Saved {document['article_count']} stories to {path.relative_to(settings.data_dir.parent)}")


def show(source: SourceConfig, settings: Settings) -> None:
    """One source for --list."""
    scraper = find_scraper(source.id)
    top = source.top_items if source.top_items is not None else settings.top_items_per_source
    print(f"{on_off(source.enabled)} {source.name} ({source.id}, {source.language}): up to {top} top stories")
    print(f"      {scraper.description}")
    for feed in source.feeds:
        print(f"      {on_off(feed.enabled)} {feed.name} ({feed.type})")
    print()


def on_off(enabled: bool) -> str:
    return "[on ]" if enabled else "[off]"


if __name__ == "__main__":
    sys.exit(main())
