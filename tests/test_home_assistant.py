"""The Home Assistant plugin, against a server that answers like Home Assistant."""

import http.server
import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone

import pytest
from nookboard.backends import SDK
from test_plugins import ROOT, THEMES, check, load  # noqa: F401

BACKEND = ROOT / "home-assistant" / "backend"
NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))
STATES = [
    {"entity_id": "sensor.temperature", "state": "23.46",
     "attributes": {"friendly_name": "거실 온도", "unit_of_measurement": "°C", "device_class": "temperature"}},
    {"entity_id": "binary_sensor.door", "state": "on", "attributes": {"friendly_name": "현관문", "device_class": "door"}},
    {"entity_id": "switch.nameless", "state": "off", "attributes": {}},
]
LOOK = {"theme": "plain", "font": "body"}


@pytest.fixture
def server():
    """Notes every request. Its token is "good"."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.seen.append((self.path, self.headers["Authorization"]))
            status, body = 404, {"message": "Entity not found."}
            if self.server.moved:
                status = 302
            elif self.headers["Authorization"] != "Bearer good":
                status = 401
            elif self.path == "/api/states":
                status, body = 200, STATES
            else:
                for state in STATES:
                    if self.path == f"/api/states/{state['entity_id']}":
                        status, body = 200, state
            self.send_response(status)
            if self.server.moved:
                self.send_header("Location", self.server.moved)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.seen, server.moved = [], None
        server.url = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield server
        server.shutdown()


def run(program, start, lines=None):
    """The messages of a program of this plugin: all of them, or the first few of one that goes on."""
    with subprocess.Popen(
        [sys.executable, str(BACKEND / program)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        encoding="utf-8", env=os.environ | {"PYTHONPATH": str(SDK)},
    ) as process:
        process.stdin.write(json.dumps(start) + "\n")
        process.stdin.flush()
        found = [json.loads(process.stdout.readline()) for _ in range(lines or 0)]
        rest, _ = process.communicate(timeout=10)
        assert process.returncode == 0
        return found if lines else [json.loads(line) for line in rest.splitlines()]


def start(url, token="good", **more):
    return {"settings": {"url": url}, "secrets": {"token": token}} | more


def test_entities_to_choose_from(server):
    assert run("entities.py", start(server.url)) == [
        {"type": "choice", "const": "switch.nameless", "title": "switch.nameless", "description": "switch.nameless"},
        {"type": "choice", "const": "sensor.temperature", "title": "거실 온도", "description": "sensor.temperature"},
        {"type": "choice", "const": "binary_sensor.door", "title": "현관문", "description": "binary_sensor.door"},
    ]


def test_why_there_are_no_entities(server):
    def reason(*args):
        [message] = run("entities.py", start(*args))
        assert message["type"] == "error"
        return message["message"]

    assert "토큰이 올바르지 않습니다" in reason(server.url, "bad")
    assert "주소를 입력하세요" in reason(" ")
    assert "연결할 수 없습니다" in reason("http://127.0.0.1:1")


def test_the_token_does_not_follow_a_redirect(server):
    server.moved = f"{server.url}/elsewhere"
    [message] = run("entities.py", start(server.url))
    assert "다른 주소" in message["message"] and [path for path, _ in server.seen] == ["/api/states"]


def test_widgets_show_only_what_was_chosen(server):
    blank = {f"{key}{i}": "" for i in range(1, 5) for key in ("entity", "name")}
    widgets = [
        {"widget": "sensor", "columns": 1, "settings": LOOK | {"entity": "sensor.temperature", "name": ""}},
        {"widget": "list", "columns": 2, "settings": LOOK | blank | {
            "entity2": "binary_sensor.door", "name2": "우리 집 문", "entity3": "sensor.gone", "entity4": "../config"}},
        {"widget": "sensor", "columns": 1, "settings": LOOK | {"entity": "", "name": ""}},
    ]
    shown = [check(message["view"]) for message in run("main.py", start(server.url, widgets=widgets), 3)]
    assert "거실 온도" in shown[0] and "23.5°" in shown[0]
    assert "우리 집 문" in shown[1] and "열림" in shown[1] and shown[1].count("찾을 수 없음") == 2
    assert "엔티티를 고르세요" in shown[2]
    assert {path.removeprefix("/api/states/") for path, _ in server.seen} == {
        "sensor.temperature", "binary_sensor.door", "sensor.gone"}


def test_a_wrong_token_is_tried_once(server):
    widget = {"widget": "sensor", "settings": LOOK | {"entity": "sensor.temperature", "name": ""}}
    [message] = run("main.py", start(server.url, "bad", widgets=[widget]), 1)
    assert "토큰" in message["message"] and "bad" not in message["message"] and len(server.seen) == 1


@pytest.mark.parametrize("url, base", [
    ("192.168.0.10", "http://192.168.0.10:8123"), ("http://192.168.0.10:8123/", "http://192.168.0.10:8123"),
    (" https://ha.example.com/lovelace/0 ", "https://ha.example.com"), ("ha:80", "http://ha:80"),
    ("http://[fd00::1]:8123", "http://[fd00::1]:8123"),
])
def test_addresses(load, url, base):  # noqa: F811
    assert load("home-assistant", "hass").base(url) == base


@pytest.mark.parametrize("url", ["ftp://ha", "http://", "http://ha:port", "http://me:pw@ha", "http://[ha"])
def test_wrong_addresses(load, url):  # noqa: F811
    hass = load("home-assistant", "hass")
    with pytest.raises(hass.Denied):
        hass.base(url)


@pytest.mark.parametrize("entity, state, more, text, on", [
    ("sensor.a", "23.46", {"unit_of_measurement": "°C"}, "23.5°", False),
    ("sensor.a", "21.0", {"unit_of_measurement": "°C"}, "21°", False),
    ("sensor.a", "-0.04", {"unit_of_measurement": "°C"}, "0°", False),
    ("sensor.a", "1234.56", {"unit_of_measurement": "W"}, "1,235 W", False),
    ("sensor.a", "48", {"unit_of_measurement": "%"}, "48%", False),
    ("sensor.a", "nan", {"unit_of_measurement": "W"}, "nan W", False),
    ("sensor.version", "2026.12", {}, "2026.12", False),
    ("sensor.a", "home", {}, "home", False),
    ("sensor.a", "unavailable", {"unit_of_measurement": "W"}, "연결 안 됨", False),
    ("sensor.a", "2026-12-23T09:05:00+00:00", {"device_class": "timestamp"}, "18:05", False),
    ("sensor.a", "2026-12-24T00:05:00+00:00", {"device_class": "timestamp"}, "12/24 9:05", False),
    ("binary_sensor.a", "on", {"device_class": "window"}, "열림", True),
    ("binary_sensor.a", "off", {"device_class": "lock"}, "잠김", False),
    ("binary_sensor.a", "off", {}, "꺼짐", False),
    ("light.a", "on", {}, "켜짐", True),
    ("lock.a", "locked", {}, "잠김", False),
    ("cover.a", "open", {}, "열림", True),
    ("person.a", "not_home", {}, "외출", False),
    ("person.a", "회사", {}, "회사", False),
    ("climate.a", "heat", {"current_temperature": 21.5}, "21.5°", True),
    ("input_number.a", "3.0", {}, "3", False),
])
def test_states_in_words(load, entity, state, more, text, on):  # noqa: F811
    hass = load("home-assistant", "hass")
    reading = hass.read({"entity_id": entity, "state": state, "attributes": more}, NOW)
    assert (reading.text, reading.on) == (text, on)


@pytest.mark.parametrize("theme", THEMES)
def test_large_numbers_in_every_theme(load, theme):  # noqa: F811
    home = load("home-assistant")
    for value in ("0", "-12.5", "123,456,789", "99.9"):
        for unit in ("°", "%", "kWh"):
            for tall in (False, True):
                check(home.draw(LOOK | {"theme": theme}, home.hass.Reading("이름", value, unit, True), 12, tall))


@pytest.mark.parametrize("entity, state, kind, danger, missing", [
    ("binary_sensor.a", "on", "smoke", True, False), ("binary_sensor.a", "off", "smoke", False, False),
    ("binary_sensor.a", "on", "door", False, False), ("alarm_control_panel.a", "triggered", None, True, False),
    ("binary_sensor.a", "unavailable", "smoke", False, True), ("sensor.a", "unknown", None, False, True),
])
def test_what_needs_attention(load, entity, state, kind, danger, missing):  # noqa: F811
    reading = load("home-assistant", "hass").read(
        {"entity_id": entity, "state": state, "attributes": {"device_class": kind}}, NOW)
    assert (reading.danger, reading.missing) == (danger, missing)


@pytest.mark.parametrize("theme", THEMES)
def test_danger_looks_unlike_a_state_that_is_on(load, theme):  # noqa: F811
    home = load("home-assistant")
    usual, danger = (home.hass.Reading("이름", "감지됨", on=True, danger=danger) for danger in (False, True))
    for tall in (False, True):
        for wrap in (lambda one: one, lambda one: [one]):
            usual_view, danger_view = (
                check(home.draw(LOOK | {"theme": theme}, wrap(one), 12, tall)) for one in (usual, danger))
            # Also where the alarm and the accent are the same red.
            assert usual_view != danger_view
