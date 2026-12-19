"""What every scraper shares: cleaning, limits, duplicates, ranking, pictures and errors.

A source's own scraper only has to read: one read_<type>() method for each `type` used in its
[[feeds]], which yields self.story(...) for each story, in the paper's own order.
"""

from __future__ import annotations

import html
import logging
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from itertools import chain, zip_longest
from urllib.parse import urljoin

import httpx

from mynews.config import FeedConfig, Settings, SourceConfig
from mynews.models import Article, SourceResult

# Fewer stories than this from a feed of this type means the site has changed: report an error.
MIN_STORIES = {"homepage": 3}

TAGS = re.compile(r"<[^>]+>")
WEB_ADDRESS = ("http://", "https://")

log = logging.getLogger(__name__)


class Scraper:
    """Reads every section that's on for one source."""

    description = "How this source is read, in one line."   # shown by: python -m mynews --list
    drop_query = False             # True = cut everything after "?" from links (tracking codes)

    def __init__(self, source: SourceConfig, settings: Settings, client: httpx.Client):
        self.source = source
        self.settings = settings
        self.client = client
        self.fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # --- For the source's own scraper to use or replace ---

    def clean_url(self, url: str) -> str:
        """Fix a story's link. Replace it for papers whose links need more work."""
        return url.split("?", 1)[0] if self.drop_query else url

    def get(self, url: str) -> httpx.Response:
        response = self.client.get(url)
        response.raise_for_status()
        return response

    def story(self, feed: FeedConfig, title: str | None, url: str | None, summary: str | None = "",
              image: str = "", published: str | None = None) -> Article:
        """One story, cleaned and ready."""
        return Article(
            source_id=self.source.id, source_name=self.source.name, language=self.source.language,
            feed=feed.name, title=clean_text(title), url=self.clean_url((url or "").strip()),
            summary=clean_text(summary), image=web_address(image), published=published,
            fetched_at=self.fetched_at)

    # --- The same for every source ---

    def run(self) -> SourceResult:
        result = SourceResult(self.source.id, self.source.name, self.source.language, self.top_items())
        sections: list[list[Article]] = []
        seen: set[str] = set()
        for feed in self.source.feeds:
            if not feed.enabled:
                continue
            try:
                sections.append(self.read(feed, seen))
            except Exception as exc:   # one broken section must not stop the others
                result.errors.append(f"{feed.name}: {type(exc).__name__}: {exc}")
                log.warning("%s, %s", self.source.name, result.errors[-1])
        result.articles = self.rank(sections)
        for article in result.articles:
            if article.top and not article.image:
                article.image = self.page_image(article.url)
        return result

    def read(self, feed: FeedConfig, seen: set[str]) -> list[Article]:
        """A section's stories: real ones only, up to the limit, without those already seen."""
        reader = getattr(self, f"read_{feed.type}", None)
        if reader is None:
            raise ValueError(f"this scraper can't read type = \"{feed.type}\"")
        found: dict[str, Article] = {}
        for story in reader(feed):
            if len(found) == self.max_items(feed):
                break
            if story.title and story.url.startswith(WEB_ADDRESS):
                found.setdefault(story.url, story)
        if len(found) < MIN_STORIES.get(feed.type, 0):
            raise ValueError(f"only {len(found)} stories found: the site may have changed")
        new = [story for url, story in found.items() if url not in seen]
        seen.update(found)
        return new

    def top_items(self) -> int:
        """Up to this many top stories. If the paper has fewer, we take what there is."""
        return self.settings.top_items_per_source if self.source.top_items is None else self.source.top_items

    def max_items(self, feed: FeedConfig) -> int:
        """How many stories to read from a section: never fewer than the top stories we want."""
        limit = feed.max_items or self.source.max_items_per_feed or self.settings.max_items_per_feed
        return max(limit, self.top_items())

    def rank(self, sections: list[list[Article]]) -> list[Article]:
        """One list, in the editors' order. Sections take turns: A1, B1, A2, B2, ..."""
        ranked = [story for story in chain.from_iterable(zip_longest(*sections)) if story]
        for position, story in enumerate(ranked, start=1):
            story.rank = position
            story.top = position <= self.top_items()
        return ranked

    def page_image(self, url: str) -> str:
        """The picture on the story's own page, or "". A missing picture is never an error."""
        try:
            page = ShareImage()
            page.feed(self.get(url).text)
        except Exception as exc:
            log.info("%s: no picture from %s (%s)", self.source.name, url, exc)
            return ""
        return web_address(urljoin(url, page.image)) if page.image else ""


class ShareImage(HTMLParser):
    """Finds og:image: the picture a page offers for sharing."""

    image = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "meta" and values.get("property") == "og:image" and not self.image:
            self.image = values.get("content") or ""


def web_address(url: str) -> str:
    """The address if it's a normal web one, otherwise ""."""
    return url if url.startswith(WEB_ADDRESS) else ""


def clean_text(value: str | None) -> str:
    """Plain text on one line: no HTML tags or codes. Accents stay as they are."""
    return " ".join(html.unescape(TAGS.sub(" ", value or "")).split())
