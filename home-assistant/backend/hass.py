"""Reads states from Home Assistant, and says them in Korean."""

import http.client
import json
import re
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

PORT = 8123
TIMEOUT = 5
ENTITY = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+")

ON_OFF = ("켜짐", "꺼짐")
# What on and off mean for a binary sensor, by its device class.
BINARY = {
    **dict.fromkeys(("door", "garage_door", "opening", "window"), ("열림", "닫힘")),
    **dict.fromkeys(("motion", "occupancy", "sound", "vibration", "moving", "smoke", "gas", "carbon_monoxide", "moisture"),
                    ("감지됨", "감지 안 됨")),
    "presence": ("집", "외출"), "lock": ("열림", "잠김"), "connectivity": ("연결됨", "연결 끊김"),
    "battery": ("부족", "정상"), "battery_charging": ("충전 중", "충전 안 함"), "plug": ("연결됨", "분리됨"),
    "problem": ("문제 있음", "정상"), "safety": ("위험", "안전"), "tamper": ("감지됨", "정상"),
    "running": ("작동 중", "멈춤"), "heat": ("뜨거움", "정상"), "cold": ("차가움", "정상"), "light": ("밝음", "어두움"),
    "update": ("업데이트 있음", "최신"), "power": ("전원 있음", "전원 없음"),
}
# Binary sensors that warn of harm to people or the home when they are on.
DANGERS = {"smoke", "gas", "carbon_monoxide", "moisture", "safety"}
WORDS = {
    "unavailable": "연결 안 됨", "unknown": "알 수 없음",
    "open": "열림", "closed": "닫힘", "opening": "여는 중", "closing": "닫는 중",
    "locked": "잠김", "unlocked": "잠금 풀림", "locking": "잠그는 중", "unlocking": "푸는 중", "jammed": "걸림",
    "home": "집", "not_home": "외출", "playing": "재생 중", "paused": "일시 정지", "idle": "대기 중", "standby": "대기 중",
    "heat": "난방", "cool": "냉방", "heat_cool": "자동", "auto": "자동", "dry": "제습", "fan_only": "송풍",
    "cleaning": "청소 중", "docked": "충전대", "returning": "돌아가는 중",
    "disarmed": "경비 해제", "armed_home": "재실 경비", "armed_away": "외출 경비", "armed_night": "야간 경비",
    "triggered": "경보 울림", "above_horizon": "해 뜸", "below_horizon": "해 짐",
    "sunny": "맑음", "clear-night": "맑음", "partlycloudy": "구름 조금", "cloudy": "흐림", "fog": "안개", "rainy": "비",
    "pouring": "폭우", "snowy": "눈", "snowy-rainy": "진눈깨비", "lightning": "번개", "lightning-rainy": "뇌우",
    "hail": "우박", "windy": "바람",
}
# Domains whose states are from Home Assistant itself. A text sensor may say "home" and mean something else.
SPOKEN = {
    "alarm_control_panel", "climate", "cover", "device_tracker", "lock", "media_player", "person", "sun", "vacuum",
    "valve", "weather",
}

# What people call the domains, for finding an entity by its kind.
KINDS = {
    "alarm_control_panel": "경비", "automation": "자동화", "binary_sensor": "감지 센서", "button": "버튼", "calendar": "일정",
    "camera": "카메라", "climate": "냉난방", "counter": "카운터", "cover": "커튼·문", "device_tracker": "위치 추적",
    "event": "이벤트", "fan": "선풍기·환풍기", "humidifier": "가습기·제습기", "input_boolean": "스위치", "input_datetime": "날짜·시각",
    "input_number": "숫자", "input_select": "선택", "input_text": "글자", "light": "조명", "lock": "잠금장치",
    "media_player": "미디어", "number": "숫자", "person": "사람", "remote": "리모컨", "scene": "장면", "script": "스크립트",
    "select": "선택", "sensor": "센서", "siren": "사이렌", "sun": "해", "switch": "스위치", "text": "글자", "timer": "타이머",
    "todo": "할 일", "update": "업데이트", "vacuum": "청소기", "valve": "밸브", "water_heater": "온수기", "weather": "날씨",
    "zone": "구역",
}


class Problem(Exception):
    """Why nothing can be read, for the person who set this up."""


class Denied(Problem):
    """Trying again would not help, and could get the Pi banned."""


@dataclass(frozen=True)
class Reading:
    name: str
    value: str
    unit: str = ""
    number: bool = False
    on: bool = False  # Something is switched on, open or detected.
    danger: bool = False  # It needs somebody to act now.
    missing: bool = False  # The value only says why there is none.

    @property
    def text(self):
        return f"{self.value}{'' if self.unit in ('', '°', '%') else ' '}{self.unit}"


# Connecting

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would send the token along to wherever the answer points."""

    def redirect_request(self, *args):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def base(url):
    """The address of the server, from what people copy out of their browser."""
    url = url.strip()
    if not url:
        raise Denied("공통 설정에서 Home Assistant 주소를 입력하세요")
    short = "://" not in url
    try:
        parts = urlsplit(f"http://{url}" if short else url)
        port = parts.port
    except ValueError:
        parts = port = None
    if not parts or parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise Denied("Home Assistant 주소가 올바르지 않습니다. 예: http://192.168.0.10:8123")
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    if port is None and short:
        port = PORT
    return f"{parts.scheme}://{host}{f':{port}' if port else ''}"


class Client:
    def __init__(self, settings, secrets):
        self.base = base(settings["url"])
        self.token = secrets["token"].strip()
        if not self.token.isascii() or not self.token.isprintable():
            raise Denied("토큰이 올바르지 않습니다")
        self._headers = {"Authorization": f"Bearer {self.token}"}

    def _get(self, path):
        """None if there is no such thing."""
        try:
            with _opener.open(urllib.request.Request(self.base + path, headers=self._headers), timeout=TIMEOUT) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 404:
                return None
            if exc.code == 401:
                raise Denied("Home Assistant 토큰이 올바르지 않습니다") from None
            if exc.code == 403:
                raise Denied("Home Assistant가 이 기기의 접속을 막았습니다") from None
            if 300 <= exc.code < 400:
                raise Denied("다른 주소로 연결됩니다. Home Assistant 주소를 확인하세요") from None
            raise Problem(f"Home Assistant가 오류를 보냈습니다 (HTTP {exc.code})") from None
        except (OSError, http.client.HTTPException) as exc:
            if isinstance(getattr(exc, "reason", exc), ssl.SSLCertVerificationError):
                raise Problem("인증서를 확인할 수 없습니다. 내부망의 http 주소를 쓰세요") from None
            if (urlsplit(self.base).hostname or "").endswith(".local"):
                raise Problem("Home Assistant를 찾을 수 없습니다. .local 대신 IP 주소를 쓰세요") from None
            raise Problem("Home Assistant에 연결할 수 없습니다. 주소를 확인하세요") from None
        except ValueError:
            raise Problem("Home Assistant의 응답이 아닙니다. 주소를 확인하세요") from None

    def states(self):
        found = self._get("/api/states")
        if not isinstance(found, list):
            raise Problem("Home Assistant의 응답이 아닙니다. 주소를 확인하세요")
        return found

    def state(self, entity):
        # Any text can be saved as an entity, and must not become another path.
        return self._get(f"/api/states/{entity}") if ENTITY.fullmatch(entity) else None


# Reading

def name(state):
    return str(state["attributes"].get("friendly_name") or state["entity_id"])


def short(number):
    """As many digits as can be read from afar."""
    text = f"{number:,.0f}" if abs(number) >= 100 else f"{number:.1f}".removesuffix(".0")
    return "0" if text in ("-0", "-0.0") else text


def as_number(value):
    """None for text, and for values such as "nan"."""
    return float(value) if re.fullmatch(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?", value) else None


def as_time(value, now):
    """A time stamp, with its date unless it is today."""
    try:
        when = datetime.fromisoformat(value).astimezone(now.tzinfo)
    except ValueError:
        return value
    clock = f"{when.hour}:{when.minute:02}"
    return clock if when.date() == now.date() else f"{when.month}/{when.day} {clock}"


def read(state, now):
    """What a state means. now has a time zone."""
    domain, value, more = state["entity_id"].split(".")[0], str(state["state"]), state["attributes"]
    kind, unit = more.get("device_class"), str(more.get("unit_of_measurement") or "")
    title = name(state)
    if value in ("unavailable", "unknown"):
        return Reading(title, WORDS[value], missing=True)
    if domain == "climate" and isinstance(more.get("current_temperature"), int | float):
        return Reading(title, short(more["current_temperature"]), "°", True, value != "off")
    if value in ("on", "off"):
        words = BINARY.get(kind, ON_OFF) if domain == "binary_sensor" else ON_OFF
        danger = domain == "binary_sensor" and kind in DANGERS and value == "on"
        return Reading(title, words[value == "off"], on=value == "on", danger=danger)
    if domain == "sensor" and kind == "timestamp":
        return Reading(title, as_time(value, now))
    number = as_number(value)
    # Without a unit it may be a code or a version, which must stay as it is.
    if number is not None and (unit or "state_class" in more or domain in ("number", "input_number", "counter")):
        return Reading(title, short(number), "°" if unit in ("°C", "°F") else unit, True)
    if domain in SPOKEN:
        return Reading(title, WORDS.get(value, value), on=value in ("open", "unlocked", "playing", "triggered"),
                       danger=domain == "alarm_control_panel" and value == "triggered")
    return Reading(title, value, unit)
