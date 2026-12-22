"""Run with the core installed: pytest tests"""

import importlib
import json
import sys
from datetime import date
from pathlib import Path

import pytest
from nookboard.plugins import Manifest
from nookboard.views import check_view

ROOT = Path(__file__).parent.parent
PLUGINS = ("clock", "calendar", "pi-status")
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
        for name in ("main", "view", "weather"):
            sys.modules.pop(name, None)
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


def test_every_plugin_has_the_same_view_module():
    assert len({(ROOT / plugin / "backend/view.py").read_bytes() for plugin in PLUGINS}) == 1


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


def test_places_match_the_settings(load):
    places = load("clock", "weather").PLACES
    manifest = json.loads((ROOT / "clock/manifest.json").read_text())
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
