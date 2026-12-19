"""BBC News: its RSS feeds are the front pages of each section, so the shared RSS reader does it all."""

from __future__ import annotations

from mynews.scrapers.rss import RssScraper


class BbcNews(RssScraper):

    description = "RSS feeds, in the feed's own order. Tracking codes are cut from the links."
    drop_query = True              # links end in "?at_medium=RSS&at_campaign=..."
