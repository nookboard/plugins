"""Stops and arrivals from the Andong bus information system."""

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

API = "https://bus.andong.go.kr/api"
AGENT = "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
KST = timezone(timedelta(hours=9))
DAY = 24 * 60
SOON = 3  # Minutes from which on a bus is highlighted.
LATE = 10  # A departure this many minutes ago is a late bus, not one of tomorrow.


@dataclass(frozen=True)
class Bus:
    route: str
    to: str
    when: str  # "곧 도착", "7분" or, if it has not departed yet, "8:25" or "내일 8:25".
    note: str  # What a time of departure refers to.
    soon: bool
    order: tuple[int, int]  # Buses on their way come first, then those that have yet to depart.
    at: str = ""  # The stop where a bus on its way was last seen.
    left: str = ""  # How far that is from here, such as "5정거장 전".

    @property
    def waiting(self):
        """Whether it has yet to depart, so that nobody knows when it gets here."""
        return self.order[0] == 2

    @property
    def toward(self):
        return f"{self.to}행"


@dataclass(frozen=True)
class Stop:
    id: int
    number: str  # The six digits that people know. The API calls it serviceId.
    name: str


def fetch(path, **query):
    # The firewall of the site refuses the user agent of urllib.
    request = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(query)}", headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def read_stops(rows):
    """By number. The API repeats a few stops."""
    return {row["serviceId"]: Stop(row["stopId"], row["serviceId"], row["stopName"]) for row in rows}


def read_bus(row, now):
    """None if nothing is known about the next bus of this route."""
    text = (row["provideType"] or "").strip()
    if text in ("", "정보 없음"):
        return None
    when, note, soon, order = text, "", False, (1, 0)
    if "곧 도착" in text:
        when, soon, order = "곧 도착", True, (0, 0)
    elif found := re.search(r"(\d+)\s*분\s*후", text):
        minutes = int(found[1])
        when, soon, order = f"{minutes}분", minutes <= SOON, (0, minutes)
    elif found := re.search(r"(\d+)시\s*(\d+)분\s*출발", text):
        hour, minute = int(found[1]), int(found[2])
        wait = hour * 60 + minute - now.hour * 60 - now.minute + LATE
        tomorrow = "다음날" in text
        # The time is that of the first stop, also when this stop is a later one.
        when, order = f"{'내일 ' * tomorrow}{hour}:{minute:02}", (2, wait + DAY if tomorrow else wait % DAY)
        note = "출발" if row["stationOrd"] == 1 else "기점 출발"
    at = left = ""
    if order[0] == 0:
        at = (row.get("lastStopName") or "").strip()
        if found := re.match(r"(\d+)\s*구간", row.get("rstop") or ""):
            left = f"{found[1]}정거장 전"
    return Bus(row["routeName"], row["via"].split("->")[-1].strip(), when, note, soon, order, at, left)


def read_buses(rows, routes, now):
    """The next buses first. Without routes, those of all routes."""
    buses = [read_bus(row, now) for row in rows if not routes or row["routeName"] in routes]
    return sorted((bus for bus in buses if bus), key=lambda bus: (bus.order, bus.route, bus.to))


def load_stops():
    return read_stops(fetch("/bus/stops"))


def load_rows(stop):
    return fetch("/bus/selectBusStopList", stopId=stop.id, locale="ko")
