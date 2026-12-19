"""The collected news on disk: one JSON file per day, plus the list of days for the web page.

    data/YYYY-MM-DD.json     a day's news and weather
    data/index.json          the list of days, newest first
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from mynews.models import SourceResult

SCHEMA_VERSION = 5                    # raise it whenever the shape of the files changes
DAY_FILES = "????-??-??.json"
INDEX_FILE = "index.json"


def build_document(results: list[SourceResult], weather: dict | None, weather_error: str | None) -> dict:
    now = datetime.now().astimezone()
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "date": now.date().isoformat(),
        "article_count": sum(len(r.articles) for r in results),
        "weather": weather,           # see mynews/weather.py; null if it's off or failed
        "weather_error": weather_error,
        "sources": [r.to_dict() for r in results],
    }


def save_document(data_dir: Path, document: dict) -> Path:
    """Save a day's news and update the list of days."""
    path = data_dir / f"{document['date']}.json"
    write_json(path, document)
    days = [{"date": day, "article_count": load_day(data_dir, day)["article_count"]}
            for day in saved_days(data_dir)]
    write_json(data_dir / INDEX_FILE, {"days": days})
    return path


def saved_days(data_dir: Path) -> list[str]:
    """Every collected day, newest first."""
    return sorted((path.stem for path in data_dir.glob(DAY_FILES)), reverse=True)


def load_day(data_dir: Path, day: str | None = None) -> dict:
    """A collected day's news (default: the newest day)."""
    days = saved_days(data_dir)
    if not days or (day and day not in days):
        raise SystemExit(f"No news saved for {day or 'any day'}. Collect it with: python -m mynews")
    return json.loads((data_dir / f"{day or days[0]}.json").read_text(encoding="utf-8"))


def top_stories(source: dict) -> list[dict]:
    """A saved source's top stories, the most important first."""
    return [article for article in source["articles"] if article["top"]]


def write_json(path: Path, content: dict) -> None:
    write_file(path, json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8"))


def write_file(path: Path, content: bytes) -> None:
    """Write under a temporary name first, so an interrupted run never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".tmp")
    part.write_bytes(content)
    part.replace(path)
