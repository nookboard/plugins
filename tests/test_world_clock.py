"""The world clock: which day it is elsewhere, and how far away in hours."""

import json
import os
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from core import SDK
from test_plugins import ROOT, check, load  # noqa: F401

SEOUL = ZoneInfo("Asia/Seoul")
MANIFEST = json.loads((ROOT / "world-clock" / "manifest.json").read_text())
SETTINGS = {key: spec["default"] for key, spec in MANIFEST["widgets"][0]["settings"]["properties"].items()}


@pytest.fixture
def world(load):  # noqa: F811
    return load("world-clock")


@pytest.mark.parametrize("city, now, note, kind", [
    ("newyork", (2026, 12, 23, 9, 0), "어제 -14시간", "moon"),
    ("newyork", (2026, 7, 1, 23, 0), "-13시간", "sun"),  # In summer time.
    ("newdelhi", (2026, 12, 23, 12, 0), "-3시간 30분", "sun"),
    ("auckland", (2026, 12, 23, 22, 0), "내일 +4시간", "moon"),
    ("tokyo", (2026, 12, 23, 5, 59), "같은 시각", "moon"),
    ("tokyo", (2026, 12, 23, 6, 0), "같은 시각", "sun"),
])
def test_day_and_difference(world, city, now, note, kind):
    look = world.Look(world.cities.find(city), datetime(*now, tzinfo=SEOUL))
    assert (look.note, look.kind) == (note, kind)


def test_the_core_keeps_the_time_of_every_city(world):
    view = check(world.draw(SETTINGS, datetime(2026, 12, 23, 9, 0, tzinfo=SEOUL)))
    for zone in ("America/New_York", "America/Los_Angeles", "Europe/London", "Australia/Sydney"):
        assert f'"zone": "{zone}"' in view
    assert '"HH:mm"' in view and '"A h:mm"' not in view
    assert '"A h:mm"' in check(world.draw(SETTINGS | {"hour12": True}, datetime(2026, 12, 23, 9, 0, tzinfo=SEOUL)))


@pytest.mark.parametrize("text", ["nowhere", "../etc/passwd", "/etc/passwd", "Asia", "\0", "가"])
def test_unknown_cities(world, text):
    now = datetime(2026, 12, 23, 9, 0, tzinfo=SEOUL)
    assert world.cities.find(text) is None
    if text != "\0":
        assert "찾을 수 없는 도시" in check(world.draw(SETTINGS | {"city1": text}, now))


def test_other_choices_of_a_city(world):
    now = datetime(2026, 12, 23, 9, 0, tzinfo=SEOUL)
    assert world.cities.find("America/St_Johns").name == "St Johns"
    none = {f"city{i}": " " for i in range(1, 5)}
    assert "도시를 고르세요" in check(world.draw(SETTINGS | none, now))


def test_cities_to_choose_from(world):
    printed = subprocess.run([sys.executable, str(ROOT / "world-clock/backend/cities.py")], capture_output=True, check=True)
    found = [json.loads(line) for line in printed.stdout.splitlines()]
    assert all(one["type"] == "choice" and set(one) <= {"type", "const", "title", "description"} for one in found)
    assert all(isinstance(text, str) for one in found for text in one.values()) and all(one["title"] for one in found)
    ids = [one["const"] for one in found]
    assert len(set(ids)) == len(ids) and {SETTINGS[f"city{i}"] for i in range(1, 5)} <= set(ids)
    for city in world.cities.CITIES.values():
        ZoneInfo(city.zone)


def test_the_backend_draws_and_ends():
    start = {"type": "start", "settings": {}, "secrets": {}, "widgets": [{"widget": "cities", "columns": 1, "settings": SETTINGS}]}
    with subprocess.Popen(
        [sys.executable, str(ROOT / "world-clock/backend/main.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, env=os.environ | {"PYTHONPATH": str(SDK)},
    ) as process:
        process.stdin.write(json.dumps(start) + "\n")
        process.stdin.flush()
        assert "뉴욕" in check(json.loads(process.stdout.readline())["view"])
        process.communicate(timeout=5)
        assert process.returncode == 0
