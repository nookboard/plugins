"""Run with the core installed: pytest tests"""

import importlib
import json
import sys
from datetime import date
from pathlib import Path

import pytest
from nookboard.backends import SDK
from nookboard.plugins import Manifest
from nookboard.views import check_view

ROOT = Path(__file__).parent.parent
PLUGINS = ("clock", "calendar", "pi-status", "weather")
THEMES = ("basic", "standby", "material", "fluent", "dot", "flip")
GB = 2**30
STATE = {
    "temperature": 51.2, "cpu": 0.21, "memory": {"used": 2.4 * GB, "total": 3.7 * GB},
    "disk": {"used": 7.2 * GB, "total": 28.6 * GB}, "uptime": 13500, "undervoltage": False,
}
BROKEN = STATE | {"temperature": 83.0, "cpu": 0.97, "uptime": 200000, "undervoltage": True}
UNKNOWN = STATE | {"temperature": None, "undervoltage": None}


@pytest.fixture
def load(monkeypatch):
    def load(plugin, module="main"):
        for name in ("main", "weather", "forecast"):
            sys.modules.pop(name, None)
        monkeypatch.syspath_prepend(SDK)
        monkeypatch.syspath_prepend(ROOT / plugin / "backend")
        return importlib.import_module(module)

    return load


def check(view):
    text = json.dumps(check_view(json.loads(json.dumps(view))), ensure_ascii=False)
    assert "None" not in text
    return text


@pytest.mark.parametrize("plugin", PLUGINS)
def test_manifest(plugin):
    manifest = Manifest.model_validate_json((ROOT / plugin / "manifest.json").read_text())
    assert manifest.api == 1 and manifest.id == plugin


@pytest.mark.parametrize("theme", THEMES)
def test_clock(load, theme):
    clock = load("clock")
    report = {"now": 3, "high": 6, "low": -2, "icon": clock.weather.icon(2, True)}
    settings = {"theme": theme, "timeFont": "body", "dateFont": "body"}
    for half in (False, True):
        for seconds in (False, True):
            chosen = settings | {"hour12": half, "seconds": seconds}
            with_weather = check(clock.draw(chosen | {"weather": True}, "Asia/Seoul", report))
            assert "3°" in with_weather and "Open-Meteo" in with_weather
            assert "Open-Meteo" not in check(clock.draw(chosen | {"weather": False}, "", report))
            assert "위도" in check(clock.draw(chosen | {"weather": True}, "", "위도를 입력하세요"))


def test_every_weather_code_has_a_valid_icon(load):
    weather = load("clock", "weather")
    for code in range(100):
        for day in (True, False):
            check({"type": "icon", "size": 9, "paths": weather.icon(code, day)})


def test_custom_place_needs_both_coordinates(load):
    weather = load("clock", "weather")
    assert weather.place({"weatherPlace": "seoul"}) == (37.57, 126.98)
    assert weather.place({"weatherPlace": "custom", "weatherLatitude": 1.0}) is None
    assert weather.place({"weatherPlace": "custom", "weatherLatitude": 0, "weatherLongitude": 0}) == (0, 0)


@pytest.mark.parametrize("plugin", ("clock", "weather"))
def test_places_match_the_settings(load, plugin):
    load(plugin)
    places = sys.modules["nookboard_weather"].PLACES
    manifest = json.loads((ROOT / plugin / "manifest.json").read_text())
    choices = manifest["settings"]["properties"]["weatherPlace"]["oneOf"]
    assert {choice["const"] for choice in choices} == {*places, "custom"}


@pytest.mark.parametrize("theme", THEMES)
def test_calendar(load, theme):
    calendar = load("calendar")
    settings = {"theme": theme, "titleFont": "body", "gridFont": "body"}
    # Months with four, five and six weeks.
    for today in (date(2026, 2, 1), date(2026, 12, 22), date(2026, 8, 31)):
        for start in ("sunday", "monday"):
            view = check(calendar.draw(settings | {"weekStart": start}, today))
            assert f"{today.year}년 {today.month}월" in view


@pytest.mark.parametrize("theme", THEMES)
def test_pi_status(load, theme):
    status = load("pi-status")
    settings = {"theme": theme, "font": "body"}
    assert "3시간 45분" in check(status.draw(settings, STATE))
    assert "전원 전압이 부족합니다" in check(status.draw(settings, BROKEN))
    check(status.draw(settings, UNKNOWN))


def weather_report(now=5.0, high=6.3, low=-2.9, rain=0):
    """An answer of the forecast API at 17:15."""
    times = [f"2026-12-{22 + hour // 24}T{hour % 24:02}:00" for hour in range(17, 36)]
    return {
        "current": {"temperature_2m": now, "apparent_temperature": now - 3, "weather_code": 0, "is_day": 1},
        "hourly": {
            "time": times, "temperature_2m": [now] * 19, "weather_code": [61] * 19, "is_day": [0] * 19,
            "precipitation_probability": [0, 0, 0, rain] + [None] * 15,
        },
        "daily": {
            "time": [f"2026-12-{day}" for day in range(22, 27)], "weather_code": [2, 71, 3, 95, 0],
            "temperature_2m_max": [high] * 5, "temperature_2m_min": [low] * 5,
            "precipitation_probability_max": [rain, None, 0, 100, 5],
        },
    }


def test_forecast_covers_every_hour(load):
    report = load("weather", "forecast").read_weather(weather_report(rain=80))
    assert [hour["name"] for hour in report["hours"]] == ["18시", "21시", "0시", "3시", "6시", "9시"]
    assert [hour["rain"] for hour in report["hours"]] == [80, 0, 0, 0, 0, 0]  # It rains at 20:00.
    assert [day["name"] for day in report["days"]] == ["오늘", "수", "목", "금", "토"]


def test_air_quality_grades(load):
    forecast = load("weather", "forecast")
    grades = [forecast.grade(value, forecast.PM25)["grade"] for value in (15, 15.4, 16, 35, 36, 75, 76)]
    assert grades == ["좋음", "좋음", "보통", "보통", "나쁨", "나쁨", "매우 나쁨"]
    air = forecast.read_air({"current": {"pm10": 80, "pm2_5": 36}})
    assert [part["bad"] for part in air.values()] == [False, True]


def test_forecast_survives_missing_air_quality(load, monkeypatch):
    forecast = load("weather", "forecast")

    def fetch(host, *_, **__):
        if "air" in host:
            raise OSError("down")
        return weather_report()

    monkeypatch.setattr(forecast, "fetch", fetch)
    assert forecast.load((0, 0), True)["air"] is None


@pytest.mark.parametrize("theme", THEMES)
def test_weather(load, theme):
    weather = load("weather")
    settings = {"theme": theme, "font": "body"}
    air = weather.forecast.read_air({"current": {"pm10": 200, "pm2_5": 5}})
    for numbers in ((5, 6.3, -2.9, 0), (-15, -8, -21, 100), (0, 0, 0, 30)):
        report = weather.forecast.read_weather(weather_report(*numbers))
        week = check(weather.draw("week", settings, report | {"air": None}))
        assert "Open-Meteo" in week and "CAMS" not in week
        assert "CAMS" not in check(weather.draw("today", settings, report | {"air": None}))
        view = check(weather.draw("today", settings, report | {"air": air}))
        assert "매우 나쁨 200" in view and "CAMS" in view
