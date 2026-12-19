"""The cover, from the original drawing:

    logo       centred at the top ([cover] logo, or the title as text), the date on the right
    story      the headline across the page, then the picture with the summary beside it
    weather    icon, temperature now, high and low, the sky

The cover story comes from one source a day, in turns (in the order of config/sources/, without the
ones that have no stories that day). It's that paper's main story.
"""

from __future__ import annotations

from datetime import date as Date

from PIL import Image

from mynews.config import Settings
from mynews.paper.layout import MEDIUM, Box, Page, Strip
from mynews.paper.pictures import printable_picture
from mynews.storage import top_stories

# The design, in mm from the top left corner of the margins. BASE = where the text stands.
LOGO_W = 57.6
TITLE_BASE, TITLE_PT = 13.0, 49          # without a logo; smaller if it's too wide
DATE_BASE, DATE_PT = 2.1, 6

HEADLINE_Y, HEADLINE_H = 21.0, 20.4
HEADLINE_PT = range(20, 8, -1)           # the biggest that fits the space
HEADLINE_LINES, HEADLINE_LEADING = 3, 1.2
HEADLINE_MIDDLE = 0.23                   # from the middle of a line down to its base, of its size

PICTURE_Y, PICTURE_W, PICTURE_H = 42.8, 21.6, 17.8
SUMMARY_X = 23.9                         # beside the picture
SUMMARY_PT, SUMMARY_LEADING, SUMMARY_LINES = 8, 9.6, 5
SUMMARY_ASCENT = 0.7                     # from the top of the first line down to its base, of its size

WEATHER_Y = 62.4
ICON_X, ICON_W, ICON_STROKE = -0.6, 7.5, 4     # the stroke in dots
ICON_DROP = 1                                  # dots below the middle
NOW_X, NOW_BASE, NOW_PT = 9.2, 6.4, 18
DETAILS_X, RANGE_BASE, SKY_BASE, DETAILS_PT = 21.0, 3.4, 6.3, 7
NO_WEATHER, NO_WEATHER_BASE = "Weather unavailable", 5.0


def picture_size(strip: Strip) -> tuple[int, int]:
    return strip.mm(PICTURE_W), strip.mm(PICTURE_H)


def cover_story(doc: dict) -> dict | None:
    """The main story of today's source."""
    stories = [top_stories(source)[0] for source in doc["sources"] if top_stories(source)]
    return stories[Date.fromisoformat(doc["date"]).toordinal() % len(stories)] if stories else None


def draw_cover(page: Page, settings: Settings, doc: dict, date: str) -> None:
    strip, box = page.strip, page.inner
    draw_title(page, settings.cover, date)
    story = cover_story(doc)
    if story:
        picture = printable_picture(settings, doc["date"], story.get("image"), picture_size(strip))
        draw_story(page, story, picture)
    y = box.y + strip.mm(WEATHER_Y)
    draw_weather(strip, Box(box.x, y, box.w, box.bottom - y), doc.get("weather"))


def draw_title(page: Page, cover: dict, date: str) -> None:
    strip, mm, box = page.strip, page.strip.mm, page.inner
    if cover["logo"]:
        strip.drawing(cover["logo"], box.x + (box.w - mm(LOGO_W)) // 2, box.y, mm(LOGO_W))
    else:
        size = strip.fit_size(cover["title"], strip.pt(TITLE_PT), "headline", box.w)
        strip.text(box.x + box.w // 2, box.y + mm(TITLE_BASE), cover["title"], size, "headline", "ms")
    strip.text(box.right, box.y + mm(DATE_BASE), date, strip.pt(DATE_PT), anchor="rs")


def draw_story(page: Page, story: dict, picture: Image.Image | None) -> None:
    strip, mm, box = page.strip, page.strip.mm, page.inner

    for points in HEADLINE_PT:
        size, leading = strip.pt(points), strip.pt(points * HEADLINE_LEADING)
        lines, whole = strip.wrap(story["title"], size, "headline", box.w, HEADLINE_LINES)
        if whole and len(lines) * leading <= mm(HEADLINE_H):
            break
    middle = box.y + mm(HEADLINE_Y + HEADLINE_H / 2)
    first = middle - leading * (len(lines) - 1) / 2 + size * HEADLINE_MIDDLE
    strip.lines(box.x, first, lines, size, leading, "headline")

    x, y = box.x, box.y + mm(PICTURE_Y)
    if picture:
        strip.paste(picture, x, y)
        x += mm(SUMMARY_X)
    size = strip.pt(SUMMARY_PT)
    lines, _ = strip.wrap(story["summary"], size, "text", box.right - x, SUMMARY_LINES)
    strip.lines(x, y + size * SUMMARY_ASCENT, lines, size, strip.pt(SUMMARY_LEADING))


def draw_weather(strip: Strip, box: Box, weather: dict | None) -> None:
    mm, small = strip.mm, strip.pt(DETAILS_PT)
    strip.rule(box.x, box.y, box.w, MEDIUM)
    if not weather:
        strip.text(box.x, box.y + mm(NO_WEATHER_BASE), NO_WEATHER, small)
        return
    icon_y = box.y + (box.h - mm(ICON_W)) // 2 + ICON_DROP
    strip.icon(weather["icon"], box.x + mm(ICON_X), icon_y, mm(ICON_W), ICON_STROKE)
    strip.text(box.x + mm(NOW_X), box.y + mm(NOW_BASE), f"{weather['temp_now']}°", strip.pt(NOW_PT), "numerals")

    x = box.x + mm(DETAILS_X)
    strip.text(x, box.y + mm(SKY_BASE), sky(weather), small)
    for text, role in (("H", "headline"), (f" {weather['temp_max']}° / ", "numerals"),
                       ("L", "headline"), (f" {weather['temp_min']}°", "numerals")):
        strip.text(x, box.y + mm(RANGE_BASE), text, small, role)
        x += round(strip.width(text, small, role))


def sky(weather: dict) -> str:
    """"Light rain 80%", or "Overcast, rain 20%"."""
    sky, chance = weather["description"], weather["rain_chance"]
    if not chance:
        return sky
    return f"{sky} {chance}%" if sky.lower().endswith("rain") else f"{sky}, rain {chance}%"
