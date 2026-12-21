"""Settings and news sources, read from the config/ folder.

Settings: config/settings.toml (yours, private) on top of config/examples/settings.example.toml.
The template is the only list of settings and their default values. So your file may leave any
setting out, and a misspelled one is reported instead of being ignored.

Sources: one file per news source, config/sources/<id>.toml.

    python -m mynews.config schedule daily_at     # show one setting (used by the deploy scripts)
"""

from __future__ import annotations

import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.toml"
SETTINGS_TEMPLATE = PROJECT_ROOT / "config" / "examples" / "settings.example.toml"
SOURCES_DIR = PROJECT_ROOT / "config" / "sources"

SOURCE_ID = re.compile(r"[a-z][a-z0-9_]*")       # a source's file name: "my_paper"
REQUIRED_SOURCE_KEYS = {"name", "language"}
REQUIRED_FEED_KEYS = {"name", "url"}


@dataclass(frozen=True)
class Settings:
    """Everything in settings.toml. Each [section] is a dict: settings.web["port"]."""

    output_dir: str
    timeout_seconds: float
    user_agent: str
    max_items_per_feed: int
    top_items_per_source: int
    web: dict
    printer: dict
    layout: dict
    fonts: dict
    cover: dict
    weather: dict
    spread: dict
    games: dict
    back: dict
    schedule: dict
    deploy: dict
    printstation: dict             # read by printstation/, not by My News

    @property
    def data_dir(self) -> Path:
        return PROJECT_ROOT / self.output_dir


@dataclass
class FeedConfig:
    """One [[feeds]] block: a section of the paper."""

    name: str
    url: str
    enabled: bool = True
    type: str = "rss"                              # read by the scraper's read_<type>() method
    max_items: int | None = None                   # overrides the source's max_items_per_feed
    options: dict = field(default_factory=dict)    # any other key, for the source's own scraper


@dataclass
class SourceConfig:
    """One config/sources/<id>.toml file."""

    id: str                                        # the file name, also the name of its scraper
    name: str
    language: str
    enabled: bool = True
    top_items: int | None = None                   # overrides top_items_per_source
    max_items_per_feed: int | None = None          # overrides the general max_items_per_feed
    feeds: list[FeedConfig] = field(default_factory=list)


def load_settings() -> Settings:
    if not SETTINGS_FILE.exists():
        raise SystemExit("Missing config/settings.toml. Create it from the template:\n"
                         "  cp config/examples/settings.example.toml config/settings.toml")
    return Settings(**_merge(_read(SETTINGS_TEMPLATE), _read(SETTINGS_FILE)))


def load_sources() -> list[SourceConfig]:
    """Every source, on or off, in file name order."""
    return [_load_source(path) for path in sorted(SOURCES_DIR.glob("*.toml"))]


def _read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"{path.name} has a typing mistake: {exc}") from None


def _merge(defaults: dict, own: dict, section: str = "") -> dict:
    """The defaults with your own values on top. Stops on unknown names and wrong types."""
    merged = dict(defaults)
    for key, value in own.items():
        name = f"[{section}] {key}" if section else key
        if key not in defaults:
            raise SystemExit(f"settings.toml: unknown setting {name}. "
                             "See config/examples/settings.example.toml for the full list.")
        default = defaults[key]
        if isinstance(default, dict) and isinstance(value, dict):
            merged[key] = _merge(default, value, key)
        elif _kind(value) != _kind(default):
            raise SystemExit(f"settings.toml: {name} must be a {_kind(default)}, not a {_kind(value)}.")
        else:
            merged[key] = value
    return merged


def _kind(value: object) -> str:
    """A plain name for a value's type. Whole and decimal numbers count as the same."""
    names = {bool: "true/false value", int: "number", float: "number", str: "text", dict: "section"}
    return names.get(type(value), type(value).__name__)


def _load_source(path: Path) -> SourceConfig:
    data = _read(path)
    if not SOURCE_ID.fullmatch(path.stem):
        raise SystemExit(f"{path.name}: use only small letters, numbers and _ in the file name")
    feeds = data.pop("feeds", [])
    _check_keys(path, data, REQUIRED_SOURCE_KEYS, set(SourceConfig.__dataclass_fields__) - {"id", "feeds"})
    for feed in feeds:
        _check_keys(path, feed, REQUIRED_FEED_KEYS)
    return SourceConfig(id=path.stem, feeds=[_feed(feed) for feed in feeds], **data)


def _feed(data: dict) -> FeedConfig:
    known = set(FeedConfig.__dataclass_fields__) - {"options"}
    return FeedConfig(**{k: v for k, v in data.items() if k in known},
                      options={k: v for k, v in data.items() if k not in known})


def _check_keys(path: Path, data: dict, required: set[str], allowed: set[str] | None = None) -> None:
    missing = required - set(data)
    unknown = set(data) - allowed if allowed else set()
    if missing:
        raise SystemExit(f"{path.name}: missing {', '.join(sorted(missing))}")
    if unknown:
        raise SystemExit(f"{path.name}: unknown {', '.join(sorted(unknown))}. Known: {', '.join(sorted(allowed))}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Use: python -m mynews.config <section> <setting>")
    print(getattr(load_settings(), sys.argv[1])[sys.argv[2]])
