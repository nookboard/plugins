"""Current weather from Open-Meteo."""

import json
import urllib.parse
import urllib.request

from nookboard_weather import icon, place  # noqa: F401


def load(spot):
    query = urllib.parse.urlencode({
        "latitude": spot[0], "longitude": spot[1], "current": "temperature_2m,weather_code,is_day",
        "daily": "temperature_2m_max,temperature_2m_min", "timezone": "auto", "forecast_days": 1,
    })
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=10) as response:
        report = json.load(response)
    current, daily = report["current"], report["daily"]
    return {
        "now": round(current["temperature_2m"]), "high": round(daily["temperature_2m_max"][0]),
        "low": round(daily["temperature_2m_min"][0]), "icon": icon(current["weather_code"], current["is_day"] == 1),
    }
