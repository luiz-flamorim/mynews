"""Folha de S.Paulo: the front page (type = "homepage") and the RSS feeds (type = "rss").

Folha has no feed for its front page, so it's read from the homepage itself: main headline first,
then the others as the page lays them out. It's plain HTML, so no browser is needed. This is the
example to follow for any paper without a front-page feed.

Extra setting for a [[feeds]] block:
    include_opinion = true     # also take the paper's editorials (default: false)
"""

from __future__ import annotations

from collections.abc import Iterator
from html.parser import HTMLParser

from mynews.config import FeedConfig
from mynews.models import Article
from mynews.scrapers.rss import RssScraper

# Links in the RSS feeds are wrapped: https://redir.folha.com.br/redir/.../*https://the-real-address
REDIRECT_HOST, REDIRECT_MARK = "redir.folha.com.br", "*"

# The homepage's CSS classes. A headline is a block holding a link, with these parts inside.
BLOCKS = {"c-headline", "c-main-headline"}
OPINION_BLOCK = "c-headline--opinion"
LINK, TITLE, SUMMARY, IMAGE = "headline__url", "headline__title", "headline__standfirst", "headline__image"
TEXT_TAGS = {"h1", "h2", "h3", "p", "span"}


class Folha(RssScraper):

    description = "The front page, read from the homepage in the editors' order, and RSS feeds."

    def clean_url(self, url: str) -> str:
        if REDIRECT_HOST in url and REDIRECT_MARK in url:
            url = url.split(REDIRECT_MARK, 1)[1]
        return super().clean_url(url)

    def read_homepage(self, feed: FeedConfig) -> Iterator[Article]:
        page = Homepage()
        page.feed(self.get(feed.url).text)
        for item in page.headlines:
            if item["opinion"] and not feed.options.get("include_opinion", False):
                continue
            yield self.story(feed, item["title"], item["url"], item["summary"],
                             image=page.images.get(item["url"], ""))


class Homepage(HTMLParser):
    """Collects the headlines in page order, and the pictures by the story they link to."""

    def __init__(self) -> None:
        super().__init__()
        self.headlines: list[dict] = []
        self.images: dict[str, str] = {}
        self.link = ""                     # the link we're inside
        self.opinion = False               # are we inside an editorial?
        self.headline: dict | None = None  # the headline being read
        self.part = ""                     # which text of it: "title", "summary" or neither

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()

        def is_a(part: str) -> bool:
            return any(name.endswith(part) for name in classes)

        if BLOCKS & set(classes):
            self.opinion = OPINION_BLOCK in classes
        if tag == "a":
            self.link = (values.get("href") or "").strip()
            if is_a(LINK):
                self.headline = {"url": self.link, "title": "", "summary": "", "opinion": self.opinion}
        elif tag == "img" and is_a(IMAGE) and self.link:
            self.images.setdefault(self.link, values.get("data-src") or values.get("src") or "")
        elif self.headline:
            if is_a(TITLE):
                self.part = "title"
            elif is_a(SUMMARY):
                self.part = "summary"

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.headline:
            self.headlines.append(self.headline)
            self.headline = None
        if tag == "a" or tag in TEXT_TAGS:
            self.part = ""

    def handle_data(self, data: str) -> None:
        if self.headline and self.part:
            self.headline[self.part] += data
