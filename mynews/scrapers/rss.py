"""Reads RSS and Atom feeds. Enough for most papers: their own scraper just builds on this one."""

from __future__ import annotations

import calendar
from collections.abc import Iterator
from datetime import datetime, timezone

import feedparser

from mynews.config import FeedConfig
from mynews.models import Article
from mynews.scrapers.base import Scraper

PICTURE_KEYS = ("media_thumbnail", "media_content")   # where feeds put pictures, best first


class RssScraper(Scraper):

    description = "RSS feeds, in the feed's own order."

    def read_rss(self, feed: FeedConfig) -> Iterator[Article]:
        # The raw bytes, so feedparser can follow the encoding the feed declares.
        parsed = feedparser.parse(self.get(feed.url).content)
        if parsed.bozo and not parsed.entries:
            raise ValueError(f"not a readable feed: {parsed.bozo_exception}")
        for entry in parsed.entries:
            yield self.story(feed, entry.get("title"), entry.get("link"), entry.get("summary"),
                             image=picture(entry),
                             published=iso_date(entry.get("published_parsed") or entry.get("updated_parsed")))


def iso_date(parts) -> str | None:
    """feedparser's date (UTC) as ISO 8601."""
    return datetime.fromtimestamp(calendar.timegm(parts), timezone.utc).isoformat() if parts else None


def picture(entry) -> str:
    """The story's picture: a thumbnail, a media file or an attached image."""
    for key in PICTURE_KEYS:
        for media in entry.get(key) or []:
            if media.get("url") and media.get("medium", "image") == "image":
                return media["url"]
    for attached in entry.get("enclosures") or []:
        if (attached.get("type") or "").startswith("image/") and attached.get("href"):
            return attached["href"]
    return ""
