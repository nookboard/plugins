"""Forecast and air quality from Open-Meteo."""

import json
import sys
import urllib.parse
import urllib.request
from datetime import date

from nookboard_weather import icon

HOURS, STEP = 6, 3  # Columns of the hourly forecast, and how many hours each covers.
DAYS = 5
WEEKDAYS = "월화수목금토일"
GRADES = ("좋음", "보통", "나쁨", "매우 나쁨")
# The highest value of every grade but the last, in µg/m³, as the Korean Ministry of Environment sets them.
PM10, PM25 = (30, 80, 150), (15, 35, 75)


def grade(value, limits):
    """The rounded value, its grade, and whether that is a bad one."""
    value = round(value)
    level = sum(value > limit for limit in limits)
    return {"value": value, "grade": GRADES[level], "bad": level >= 2}


def fetch(host, path, spot, **query):
    query = urllib.parse.urlencode({"latitude": spot[0], "longitude": spot[1], "timezone": "auto", **query})
    with urllib.request.urlopen(f"https://{host}/v1/{path}?{query}", timeout=10) as response:
        return json.load(response)


def read_weather(report):
    current, hourly, daily = report["current"], report["hourly"], report["daily"]
    hours = []
    for i in range(1, 1 + HOURS * STEP, STEP):  # The hour that is already running is shown as "now".
        rain = hourly["precipitation_probability"][i:i + STEP]
        hours.append({
            "name": f"{int(hourly['time'][i][11:13])}시",
            "icon": icon(hourly["weather_code"][i], hourly["is_day"][i] == 1),
            "degrees": round(hourly["temperature_2m"][i]),
            "rain": max(chance or 0 for chance in rain),
        })
    days = [
        {
            "name": "오늘" if i == 0 else WEEKDAYS[date.fromisoformat(daily["time"][i]).weekday()],
            "icon": icon(daily["weather_code"][i], True),
            "high": round(daily["temperature_2m_max"][i]), "low": round(daily["temperature_2m_min"][i]),
            "rain": daily["precipitation_probability_max"][i] or 0,
        }
        for i in range(DAYS)
    ]
    return {
        "now": round(current["temperature_2m"]), "feels": round(current["apparent_temperature"]),
        "icon": icon(current["weather_code"], current["is_day"] == 1), "hours": hours, "days": days,
    }


def read_air(report):
    current = report["current"]
    return {"미세": grade(current["pm10"], PM10), "초미세": grade(current["pm2_5"], PM25)}


def load(spot, air):
    """The weather, with the air quality or None if only that is missing."""
    report = read_weather(fetch(
        "api.open-meteo.com", "forecast", spot, current="temperature_2m,apparent_temperature,weather_code,is_day",
        hourly="temperature_2m,weather_code,is_day,precipitation_probability", forecast_hours=1 + HOURS * STEP,
        daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max", forecast_days=DAYS,
    ))
    report["air"] = None
    if air:
        try:
            report["air"] = read_air(fetch("air-quality-api.open-meteo.com", "air-quality", spot, current="pm10,pm2_5"))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"air quality: {exc}", file=sys.stderr)
    return report
