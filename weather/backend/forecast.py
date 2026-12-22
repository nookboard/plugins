"""Forecast from Open-Meteo."""

import json
import urllib.parse
import urllib.request
from datetime import date

HOURS, STEP = 4, 3  # Columns of the hourly forecast after the current one, and how many hours each covers.
DAYS = 5
WEEKDAYS = "월화수목금토일"


def read(report):
    current, hourly, daily = report["current"], report["hourly"], report["daily"]
    # The hour that is already running is shown as "now".
    hours = [
        {"name": f"{int(hourly['time'][i][11:13])}시", "degrees": round(hourly["temperature_2m"][i])}
        for i in range(1, 1 + HOURS * STEP, STEP)
    ]
    days = [
        {
            "name": "오늘" if i == 0 else WEEKDAYS[date.fromisoformat(daily["time"][i]).weekday()],
            "code": int(daily["weather_code"][i]),
            "high": round(daily["temperature_2m_max"][i]), "low": round(daily["temperature_2m_min"][i]),
            "rain": daily["precipitation_probability_max"][i] or 0,
        }
        for i in range(DAYS)
    ]
    now = round(current["temperature_2m"])
    return {
        "now": now, "code": int(current["weather_code"]), "day": current["is_day"] == 1,
        "rain": max(chance or 0 for chance in hourly["precipitation_probability"][:1 + HOURS * STEP]),
        "hours": [{"name": "지금", "degrees": now}, *hours], "days": days,
    }


def load(spot):
    query = urllib.parse.urlencode({
        "latitude": spot[0], "longitude": spot[1], "timezone": "auto",
        "current": "temperature_2m,weather_code,is_day",
        "hourly": "temperature_2m,precipitation_probability", "forecast_hours": 1 + HOURS * STEP,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": DAYS,
    })
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=10) as response:
        return read(json.load(response))
