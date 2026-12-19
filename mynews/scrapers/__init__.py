"""The scrapers. Each news source has its own, with the same name as its config file:

    config/sources/my_paper.toml   what to collect: sections, on/off, how many stories
    mynews/scrapers/my_paper.py    how to read that paper

Nothing has to be registered anywhere. base.py and rss.py are the shared parts. A source without
its own scraper is read as plain RSS (rss.py).
"""

from __future__ import annotations

import importlib
import importlib.util

from mynews.scrapers.base import Scraper
from mynews.scrapers.rss import RssScraper


def find_scraper(source_id: str) -> type[Scraper]:
    """The scraper class in mynews/scrapers/<source_id>.py, or the plain RSS one."""
    name = f"{__name__}.{source_id}"
    if importlib.util.find_spec(name) is None:
        return RssScraper
    for item in vars(importlib.import_module(name)).values():
        if isinstance(item, type) and issubclass(item, Scraper) and item.__module__ == name:
            return item
    raise SystemExit(f"mynews/scrapers/{source_id}.py has no scraper class in it")
