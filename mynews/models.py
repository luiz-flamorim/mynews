"""The shape of the collected news, the same for every source."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field


@dataclass
class Article:
    """One story."""

    source_id: str                 # "my_paper", the source's file name
    source_name: str               # "My Paper"
    feed: str                      # the section it came from
    language: str                  # "en", "pt", ...
    title: str
    url: str
    summary: str = ""
    image: str = ""                # the address of its picture
    published: str | None = None   # ISO 8601, UTC; None if the source doesn't say
    fetched_at: str = ""           # ISO 8601, UTC
    rank: int = 0                  # 1 = the most important, in the editors' order
    top: bool = False              # one of the source's top stories
    id: str = field(init=False)

    def __post_init__(self) -> None:
        self.id = short_id(self.url)


@dataclass
class SourceResult:
    """What one source gave in a run, including errors."""

    source_id: str
    source_name: str
    language: str
    top_items: int                 # how many top stories were asked for
    articles: list[Article] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if not self.errors:
            return "ok"
        return "partial" if self.articles else "failed"

    def to_dict(self) -> dict:
        return {**asdict(self), "status": self.status, "article_count": len(self.articles)}


def short_id(url: str) -> str:
    """A short name made from an address. Always the same for the same address."""
    return hashlib.sha1(url.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
