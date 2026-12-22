"""Current weather from Open-Meteo."""

import json
import urllib.parse
import urllib.request

from nookboard_weather import place  # noqa: F401


def load(spot):
    query = urllib.parse.urlencode({
        "latitude": spot[0], "longitude": spot[1], "current": "temperature_2m,weather_code,is_day", "timezone": "auto",
    })
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=10) as response:
        current = json.load(response)["current"]
    return {
        "now": round(current["temperature_2m"]), "code": int(current["weather_code"]), "day": current["is_day"] == 1,
    }
