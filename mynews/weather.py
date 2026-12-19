"""Today's weather from Open-Meteo (free, no API key): https://open-meteo.com

    python -m mynews.weather      # show it for the [weather] coordinates in your settings

The collector saves it with the day's news. Your location is private: it's only in your settings.
"""

from __future__ import annotations

import json

import httpx

from mynews.config import Settings, load_settings
from mynews.net import http_client

NOW = "temperature_2m"
TODAY = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"

# The weather codes (WMO) that mean the same to us -> what we call it, and its icon in mynews/paper/icons.
SKY = {
    (0,): ("Clear", "sun"),
    (1,): ("Mainly clear", "sun"),
    (2,): ("Partly cloudy", "cloud"),
    (3,): ("Overcast", "cloud"),
    (45, 48): ("Fog", "cloud-fog"),
    (51, 53, 55): ("Drizzle", "cloud-rain"),
    (56, 57): ("Freezing drizzle", "cloud-rain"),
    (61,): ("Light rain", "cloud-rain"),
    (63,): ("Rain", "cloud-rain"),
    (65,): ("Heavy rain", "cloud-rain"),
    (66, 67): ("Freezing rain", "cloud-rain"),
    (71,): ("Light snow", "cloud-snow"),
    (73,): ("Snow", "cloud-snow"),
    (75,): ("Heavy snow", "cloud-snow"),
    (77,): ("Snow grains", "snowflake"),
    (80, 81): ("Showers", "cloud-rain"),
    (82,): ("Heavy showers", "cloud-rain"),
    (85, 86): ("Snow showers", "cloud-snow"),
    (95,): ("Thunderstorm", "cloud-storm"),
    (96, 99): ("Thunderstorm", "cloud-bolt"),
}
UNKNOWN_SKY = ("", "cloud")


def fetch(settings: Settings, client: httpx.Client) -> dict:
    """Today's forecast. Raises if the service doesn't answer as expected."""
    response = client.get(settings.weather["api_url"], params={
        "latitude": settings.weather["latitude"], "longitude": settings.weather["longitude"],
        "current": NOW, "daily": TODAY, "timezone": "auto", "forecast_days": 1,
    })
    response.raise_for_status()
    data = response.json()
    today = {key: values[0] for key, values in data["daily"].items()}
    description, icon = next((sky for codes, sky in SKY.items() if today["weather_code"] in codes), UNKNOWN_SKY)
    return {
        "description": description,
        "icon": icon,
        "temp_now": round(data["current"][NOW]),
        "temp_max": round(today["temperature_2m_max"]),
        "temp_min": round(today["temperature_2m_min"]),
        "rain_chance": today["precipitation_probability_max"],
    }


def collect(settings: Settings, client: httpx.Client) -> tuple[dict | None, str | None]:
    """(weather, error). Never raises: the weather must not stop the news."""
    if not settings.weather["enabled"]:
        return None, None
    try:
        return fetch(settings, client), None
    except Exception as exc:
        return None, f"weather: {type(exc).__name__}"   # not the message: it has your coordinates in it


if __name__ == "__main__":
    settings = load_settings()
    with http_client(settings) as client:
        print(json.dumps(fetch(settings, client), ensure_ascii=False, indent=2))
