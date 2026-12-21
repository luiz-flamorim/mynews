"""The print station's settings: [printer] and [printstation] in config/settings.toml.

Their defaults are in config/examples/settings.example.toml. A setting that isn't there is a mistake.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

PRIVATE = "data"                         # git-ignored: uploads stay out of the repository
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.toml"
SETTINGS_TEMPLATE = PROJECT_ROOT / "config" / "examples" / "settings.example.toml"
SECTIONS = ("printer", "printstation")


def load() -> dict[str, dict]:
    """{"printer": {...}, "printstation": {...}}: the defaults with your own values on top."""
    defaults = read(SETTINGS_TEMPLATE)
    own = read(SETTINGS_FILE) if SETTINGS_FILE.exists() else {}
    settings = {}
    for section in SECTIONS:
        unknown = set(own.get(section, {})) - set(defaults[section])
        if unknown:
            raise SystemExit(f"settings.toml: unknown setting in [{section}]: {', '.join(sorted(unknown))}")
        settings[section] = {**defaults[section], **own.get(section, {})}
    return settings


def read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"{path.name} has a typing mistake: {exc}") from None


def folder(settings: dict) -> Path:
    """Where the uploaded files are kept: always inside data/, which git ignores."""
    path = (PROJECT_ROOT / settings["printstation"]["folder"]).resolve()
    if not path.is_relative_to(PROJECT_ROOT / PRIVATE):
        raise SystemExit(f"[printstation] folder must be inside {PRIVATE}/, so uploads never reach git.")
    return path
