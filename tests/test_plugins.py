"""Run with the core installed: pytest tests"""

import importlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest
from nookboard.backends import SDK
from nookboard.plugins import read_manifest
from nookboard.views import check_view

ROOT = Path(__file__).parent.parent
PLUGINS = ("clock", "calendar", "pi-status", "weather", "andong-bus", "home-assistant", "world-clock")
sys.path.insert(0, str(SDK))
from nookboard_themes import THEMES  # noqa: E402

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
        for name in ("main", "weather", "forecast", "arrivals", "hass", "entities", "cities"):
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
    manifest = read_manifest((ROOT / plugin / "manifest.json").read_bytes())
    # Older cores have no themes, and would install a plugin that cannot run.
    assert manifest.api == 1 and manifest.id == plugin and manifest.core
    # Without them, the store lists the plugin under "other" and has nothing to say about it.
    assert manifest.category != "other" and manifest.store.headline and manifest.store.color


@pytest.mark.parametrize("plugin", PLUGINS)
def test_the_core_lists_the_themes(plugin):
    for widget in json.loads((ROOT / plugin / "manifest.json").read_text())["widgets"]:
        theme = widget["settings"]["properties"]["theme"]
        assert theme["format"] == "theme" and theme["default"] == "plain" and "oneOf" not in theme


@pytest.mark.parametrize("theme", THEMES)
def test_clock(load, theme):
    clock = load("clock")
    now = datetime(2026, 12, 22, 20, 48, 56)
    report = {"now": 3, "code": 2, "day": False}
    settings = {"theme": theme, "timeFont": "body", "dateFont": "body"}
    for half in (False, True):
        for seconds in (False, True):
            chosen = settings | {"hour12": half, "seconds": seconds}
            with_weather = check(clock.draw(chosen | {"weather": True}, "Asia/Seoul", report, now))
            assert "3°" in with_weather and "Open-Meteo" in with_weather
            assert "Open-Meteo" not in check(clock.draw(chosen | {"weather": False}, "", report, now))
            assert "위도" in check(clock.draw(chosen | {"weather": True}, "", "위도를 입력하세요", now))


@pytest.mark.parametrize("theme", THEMES)
def test_clock_at_every_hour_and_in_every_weather(load, theme):
    clock = load("clock")
    settings = {"theme": theme, "timeFont": "body", "dateFont": "body", "hour12": False, "seconds": True, "weather": True}
    for hour in range(24):
        now = datetime(2026, 12, 22, hour, 7)
        check(clock.draw(settings, "", None, now))
        for code in (0, 2, 3, 45, 61, 73, 95):
            check(clock.draw(settings, "", {"now": -12, "code": code, "day": 7 <= hour < 18}, now))


def test_every_weather_code_has_a_valid_icon(load):
    load("clock")
    icon = sys.modules["nookboard_weather"].icon
    for code in range(100):
        for day in (True, False):
            check({"type": "icon", "size": 9, "paths": icon(code, day)})


def test_custom_place_needs_both_coordinates(load):
    weather = load("clock", "weather")
    assert weather.place({"weatherPlace": "seoul"}) == (37.57, 126.98)
    assert weather.place({"weatherPlace": "custom", "weatherLatitude": 1.0}) is None
    assert weather.place({"weatherPlace": "custom", "weatherLatitude": 0, "weatherLongitude": 0}) == (0, 0)
    assert weather.place({"weatherPlace": "36.56,128.73 안동시, 경상북도"}) == (36.56, 128.73)
    assert weather.place({"weatherPlace": ""}) is None


@pytest.mark.parametrize("plugin", ("clock", "weather"))
def test_settings_from_before_the_search_stay_valid(plugin):
    manifest = read_manifest((ROOT / plugin / "manifest.json").read_bytes())
    for old in ({}, {"weatherPlace": "busan"},
                {"weatherPlace": "custom", "weatherLatitude": 36.57, "weatherLongitude": 128.73}):
        assert manifest.errors(old) == []


@pytest.mark.parametrize("plugin", ("clock", "weather"))
def test_places_are_found_without_the_rest_of_the_plugin(alone, plugin):
    old = {"weatherPlace": "custom", "weatherLatitude": 36.57, "weatherLongitude": 128.73}
    # Neither needs the network: what the old setting is called, and coordinates.
    for number, (query, title) in enumerate((("", "36.57, 128.73"), ("35.1, 129", "35.1, 129"))):
        process = alone(plugin, "places.py", name=f"app{number}")
        answer, errors = process.communicate(json.dumps({"settings": old, "query": query}) + "\n", timeout=20)
        assert process.returncode == 0 and json.loads(answer)["title"] == title, errors


@pytest.mark.parametrize("theme", THEMES)
def test_calendar(load, theme):
    calendar = load("calendar")
    settings = {"theme": theme, "titleFont": "body", "gridFont": "body"}
    # Months with four, five and six weeks.
    for today in (datetime(2026, 2, 1), datetime(2026, 12, 22), datetime(2026, 8, 31)):
        for start in ("sunday", "monday"):
            view = check(calendar.draw(settings | {"weekStart": start}, today))
            assert f"{today.month}월" in view and f'"{today.day}' in view


@pytest.mark.parametrize("theme", THEMES)
def test_pi_status(load, theme):
    status = load("pi-status")
    settings = {"theme": theme, "font": "body"}
    assert "3시간 45분" in check(status.draw(settings, STATE))
    assert "전원 전압이 부족합니다" in check(status.draw(settings, BROKEN))
    check(status.draw(settings, UNKNOWN))


def weather_report(now=5.0, high=6.3, low=-2.9, rain=0, code=0):
    """An answer of the forecast API at 17:15."""
    times = [f"2026-12-{22 + hour // 24}T{hour % 24:02}:00" for hour in range(17, 30)]
    return {
        "current": {"temperature_2m": now, "weather_code": code, "is_day": 1},
        "hourly": {
            "time": times, "temperature_2m": [now + i for i in range(13)],
            "precipitation_probability": [0, 0, 0, rain] + [None] * 9,
        },
        "daily": {
            "time": [f"2026-12-{day}" for day in range(22, 27)], "weather_code": [2, 71, 3, 95, 0],
            "temperature_2m_max": [high] * 5, "temperature_2m_min": [low] * 5,
            "precipitation_probability_max": [rain, None, 0, 100, 5],
        },
    }


def test_forecast(load):
    report = load("weather", "forecast").read(weather_report(rain=80))
    assert [(hour["name"], hour["degrees"]) for hour in report["hours"]] == [
        ("지금", 5), ("18시", 6), ("21시", 9), ("0시", 12), ("3시", 15),
    ]
    assert report["rain"] == 80  # At 20:00, between two columns.
    assert [day["name"] for day in report["days"]] == ["오늘", "수", "목", "금", "토"]
    assert [day["rain"] for day in report["days"]] == [80, 0, 0, 100, 5]


@pytest.mark.parametrize("theme", THEMES)
def test_weather(load, theme):
    weather = load("weather")
    settings = {"theme": theme, "font": "body"}
    for numbers in ((5, 6.3, -2.9, 0), (-15, -8, -21, 100, 73), (0, 0, 0, 30, 45), (38, 39, 30, 90, 95)):
        report = weather.forecast.read(weather_report(*numbers))
        today = check(weather.draw("today", settings, report))
        assert "Open-Meteo" in today and ("강수 " in today) == (numbers[3] >= 30)
        week = check(weather.draw("week", settings, report))
        assert "Open-Meteo" in week and "100%" in week


NOON = datetime(2026, 12, 23, 12, 0)
BUS = {"theme": "plain", "font": "body", "stop": "540413", "routes": "", "name": ""}


def bus_row(route, text, order=5, via="교보생명 -> 하회마을", at=None, left=None):
    return {"routeName": route, "via": via, "stationOrd": order, "provideType": text, "lastStopName": at, "rstop": left}


def test_buses_are_sorted_by_when_they_come(load):
    arrivals = load("andong-bus", "arrivals")
    rows = [
        bus_row("1", "정보 없음"), bus_row("2", "6시 10분 출발 예정"), bus_row("3", "12시 30분 출발 예정", order=1),
        bus_row("4", "약 12분후 도착"), bus_row("5", "곧 도착"), bus_row("6", "약 3분후 도착"), bus_row("7", None),
        bus_row("8", "11시 55분 출발 예정"), bus_row("9", "우회 운행"),
    ]
    buses = arrivals.read_buses(rows, set(), NOON)
    assert [(bus.route, bus.when, bus.note, bus.soon) for bus in buses] == [
        ("5", "곧 도착", "", True), ("6", "3분", "", True), ("4", "12분", "", False), ("9", "우회 운행", "", False),
        ("8", "11:55", "기점 출발", False), ("3", "12:30", "출발", False), ("2", "6:10", "기점 출발", False),
    ]
    assert buses[0].to == "하회마을"


def test_a_bus_on_its_way_shows_where_it_is(load):
    bus = load("andong-bus")
    rows = [bus_row("210", "약 4분후 도착", at="학산아파트", left="5구간전"), bus_row("110", "13시 5분 출발 예정", left="기점")]
    for tall in (False, True):
        view = check(bus.draw(BUS, "안동역", bus.arrivals.read_buses(rows, set(), NOON), NOON, tall))
        # The other bus is nowhere yet, so its row must not look as if it were at its last stop.
        assert "학산아파트" in view and "5정거장 전" in view and '"하회마을"' not in view and "하회마을행" in view


def test_a_bus_of_tomorrow_says_so_and_comes_last(load):
    arrivals = load("andong-bus", "arrivals")
    rows = [bus_row("1", "다음날 12시 30분 출발 예정"), bus_row("2", "21시 05분 출발 예정")]
    assert [bus.when for bus in arrivals.read_buses(rows, set(), NOON)] == ["21:05", "내일 12:30"]


def test_only_chosen_routes_are_shown(load):
    bus = load("andong-bus")
    stop = bus.arrivals.Stop(1, "540413", "안동터미널")
    rows = {stop: [bus_row(route, "곧 도착") for route in ("11", "110", "순환1", "순환1-1")]}
    view = check(bus.show(BUS | {"routes": " 110, 순환1 "}, {"540413": stop}, rows, NOON))
    assert '"110"' in view and '"순환1"' in view and '"11"' not in view and "순환1-1" not in view


def test_bus_widget_says_what_is_missing(load):
    bus = load("andong-bus")
    stops = bus.arrivals.read_stops([{"stopId": 1, "serviceId": "540413", "stopName": "안동터미널"}] * 2)
    rows = {stop: [bus_row("110", "정보 없음")] for stop in stops.values()}
    assert "정류장을 고르세요" in check(bus.show(BUS | {"stop": " "}, stops, {}, NOON))
    assert "999999번 정류장을 찾을 수 없습니다" in check(bus.show(BUS | {"stop": "999999"}, stops, {}, NOON))
    empty = check(bus.show(BUS, stops, rows, NOON))
    assert "안동터미널" in empty and "버스가 없습니다" in empty
    assert "집 앞" in check(bus.show(BUS | {"name": "집 앞"}, stops, rows, NOON))


@pytest.mark.parametrize("theme", THEMES)
def test_andong_bus(load, theme):
    bus = load("andong-bus")
    rows = [
        bus_row("순환1-1", "곧 도착"), bus_row("급행2", "약 12분후 도착", via="봉정사 -> 안동시농산물도매시장앞"),
        bus_row("110", "8시 25분 출발 예정"), bus_row("210", "21시 05분 출발 예정", order=1), bus_row("999", "정보 없음"),
    ]
    buses = bus.arrivals.read_buses(rows, set(), NOON)
    for hour in (3, 12):
        view = check(bus.draw(BUS | {"theme": theme}, "안동역(안동터미널)", buses, NOON.replace(hour=hour)))
        assert all(text in view for text in ("안동역", "순환1-1", "곧 도착", "12분", "8:25", "기점"))


def test_stops_to_choose_from(load, monkeypatch):
    bus = load("andong-bus")
    choices = json.loads((ROOT / "andong-bus" / "stops.json").read_text())
    assert len({choice["const"] for choice in choices}) == len(choices) > 1000
    assert all(set(choice) == {"const", "title", "description"} for choice in choices)

    monkeypatch.syspath_prepend(ROOT / "tools")
    rows = [{"stopId": i, "serviceId": str(i), "stopName": name} for i, name in enumerate("가나나다")]
    found = importlib.import_module("andong_stops").choices(bus.arrivals.read_stops(rows), [rows[:3], rows[:2]])
    assert [(one["const"], one["description"]) for one in found] == [("0", "다음 나 · 0"), ("1", "종점 · 1"), ("2", "종점 · 2")]


def test_the_table_of_holidays():
    table = json.loads((ROOT / "calendar" / "backend" / "holidays.json").read_text())
    assert list(table) == [str(year) for year in range(2026, 2037)]
    # Of the lunar calendar, a substitute, and one of the sun.
    assert {"9-25", "10-5", "12-25"} <= set(table["2026"]) and "12-24" not in table["2026"]
    for year, days in table.items():
        for day in days:
            datetime.strptime(f"{year}-{day}", "%Y-%m-%d")


def test_a_year_without_holidays_still_has_a_calendar(load):
    calendar = load("calendar")
    check(calendar.draw({"theme": "plain", "titleFont": "body", "gridFont": "body", "weekStart": "sunday"}, datetime(2050, 12, 25)))


@pytest.mark.parametrize("hour, shown", [(8, "h:mm"), (12, "h:mm")])
def test_the_clock_on_one_line_has_no_zero_in_front(load, hour, shown):
    clock = load("clock")
    settings = {"theme": "plain", "timeFont": "body", "dateFont": "body", "hour12": True, "seconds": False, "weather": False}
    assert f'"time": "{shown}"' in check(clock.draw(settings, "", None, datetime(2026, 12, 22, hour, 48)))


@pytest.fixture
def alone(tmp_path):
    """Starts Python where the core runs a backend: only the folder "backend" of the plugin is there."""
    def alone(plugin, *args, name="app"):
        app = tmp_path / name
        shutil.copytree(ROOT / plugin / "backend", app)
        return subprocess.Popen([sys.executable, "-s", "-B", *args], cwd=app, text=True, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env={"PYTHONPATH": str(SDK), "LANG": "C.UTF-8"})

    return alone


@pytest.mark.parametrize("plugin", PLUGINS)
def test_backends_start_without_the_rest_of_the_plugin(alone, plugin):
    process = alone(plugin, "-c", "import main")
    _, errors = process.communicate(timeout=20)
    assert process.returncode == 0, errors


def test_the_calendar_runs_without_the_rest_of_the_plugin(alone):
    settings = {"theme": "plain", "titleFont": "body", "gridFont": "body", "weekStart": "sunday"}
    process = alone("calendar", "main.py")
    process.stdin.write(json.dumps({"settings": {"timeZone": "Asia/Seoul"}, "widgets": [{"settings": settings}]}) + "\n")
    process.stdin.flush()
    first = process.stdout.readline()
    _, errors = process.communicate(timeout=20)  # Closes its input, which asks it to end.
    assert first and json.loads(first)["type"] == "view" and process.returncode == 0, errors
