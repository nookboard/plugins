"""The next buses at a stop in Andong, in the themes of the clock."""

import http.client
import json
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime

import arrivals
from nookboard_plugin import Screen, begin
from nookboard_scene import (
    BOARD, CREAM, DIM, RED, UNLIT, YELLOW, discs, flap, page, panel, ribbons, right, set_fonts, shapes, sky, words,
)

ROWS = 4
TOP, STEP = 13.5, 13  # Where the first bus is, and how far the next one is below it.
REFRESH = 15
QUIET = 60  # While no bus is on its way.
RETRY = 15
STALE = 90  # Older arrivals would send people to buses that have left.


@dataclass(frozen=True)
class Look:
    """The colors of a theme. "on" and "hot" are for a bus that is about to arrive."""

    bg: object
    ink: str
    quiet: str
    route: str
    row: str
    hot: str
    on: str
    radius: float = 2
    font: str = "body"
    weight: int = 700


PLAIN = Look("#101418", "#f2f4f5", "#a3adb5", "#ffb454", "#1b2127", "#ffb454", "#101418", weight=600)
POSTER = Look("#1746ff", "#fff", "#d9e3ff", "#fff", "#0f36d6", "#ffd400", "#0a0a0c", 0, weight=900)
PETAL = Look("#bfe3ff", "#0b2a55", "#3f6596", "#0b3a75", "#fff", "#ffd45c", "#0b2a55", 5.8, weight=800)
WAVE = Look({"stops": [[0, "#eaf3ff"], [1, "#c4dcfb"]], "angle": 135}, "#0b2545", "#33517a", "#0f5fc2", "#ffffffd9",
            "#0f5fc2", "#fff")
PIXEL = Look("#000", "#fff", DIM, "#fff", "#00000000", RED, "#000", 0, "tech")
AIRPORT = Look(BOARD, CREAM, "#c9c2b0", YELLOW, "#00000000", YELLOW, BOARD, font="tech")
WINDOW = Look(None, "#fff", "#e3eefb", "#ffe9a8", "#0b1f3d73", "#ffe9a8", "#17304f", 2.5)


def wide(value):
    """About how many times its size a text is wide. Korean letters are square."""
    return sum(0.92 if char >= "가" else 0.3 if char in " :-.()" else 0.6 for char in value)


def shrink(value, width, largest):
    return min(largest, width / max(wide(value), 1))


def head(look, title):
    return [
        words(title, shrink(title, 70, 6.4), 5, 3.6, look.ink, look.weight),
        right("HH:mm", 6.4, 95, 3.6, look.quiet, 600, clock=True),
    ]


def line(look, bus, y):
    ink, quiet, route = (look.on,) * 3 if bus.soon else (look.ink, look.quiet, look.route)
    size, when = shrink(bus.route, 19.5, 7.6), shrink(bus.when, 24, 7.6)
    middle = y + 5.8
    return [
        panel(3.5, y, 93, 11.6, look.hot if bus.soon else look.row, look.radius),
        words(bus.route, size, 6.5, middle - size / 2, route, look.weight),
        words(bus.to, 5, 28.5, middle - (4.7 if bus.note else 2.5), ink, 500, w=40),
        words(bus.note, 4, 28.5, middle + 0.9, quiet, 500) if bus.note else None,
        right(bus.when, when, 93.5, middle - when / 2, ink, look.weight),
    ]


def flaps(look, bus, y):
    color = YELLOW if bus.soon else CREAM
    to = f"{bus.to[:8]}…" if len(bus.to) > 9 else bus.to
    return [
        flap(bus.route, shrink(bus.route, 17, 6.8), 4, y, 20, 11.6, YELLOW),
        flap(to, shrink(to, 36, 5.2), 25.2, y, 39, 11.6, color),
        flap(bus.when, shrink(bus.when, 24, 6.8), 65.4, y, 30.6, 11.6, color)
        if not bus.note else [
            flap(bus.when, 6, 65.4, y, 18.6, 11.6), flap(bus.note[:2], 4.4, 85.2, y, 10.8, 11.6, look.quiet),
        ],
    ]


def behind(theme):
    """What a theme draws under the buses."""
    if theme == "wave":
        return ribbons(88, 66, 1.1)
    if theme == "pixel":
        rule = [(5 + i * 2.5, TOP - 1 + j * STEP) for j in range(ROWS + 1) for i in range(37)]
        return shapes(UNLIT, *discs(rule, 0.45))
    return None


THEMES = {
    "plain": PLAIN, "poster": POSTER, "petal": PETAL, "wave": WAVE, "pixel": PIXEL, "airport": AIRPORT,
    "window": WINDOW,
}


def draw(settings, title, content, now):
    """The content is a list of buses, or a text that says why there is none."""
    theme = settings["theme"]
    look = THEMES[theme]
    bg = look.bg or sky("day" if 7 <= now.hour < 18 else "night")[0]
    if isinstance(content, str):
        rows = words(content, 5.4, 5, 28, look.ink, 600, w=90, align="center", wrap=True)
    else:
        one = flaps if theme == "airport" else line
        rows = [one(look, bus, TOP + i * STEP) for i, bus in enumerate(content[:ROWS])]
    font = settings["font"] if settings["font"] != "body" else look.font
    return set_fonts(page(bg, behind(theme), head(look, title), rows), {"text": font})


def routes(settings):
    return set(re.split(r"[,\s]+", settings["routes"].strip())) - {""}


def show(settings, stops, rows, now):
    """The view of one widget."""
    number = settings["stop"].strip()
    if not number:
        return draw(settings, "안동 버스", "위젯 설정에서 정류장 번호를 입력하세요", now)
    stop = stops.get(number)
    if stop is None:
        return draw(settings, "안동 버스", f"{number}번 정류장을 찾을 수 없습니다", now)
    buses = arrivals.read_buses(rows[stop], routes(settings), now)
    return draw(settings, settings["name"].strip() or stop.name, buses or "도착 예정인 버스가 없습니다", now)


def moving(rows):
    """Whether any bus is on its way to one of the stops."""
    return any(re.search(r"도착|분\s*후", row["provideType"] or "") for found in rows.values() for row in found)


def fail(message):
    print(json.dumps({"type": "error", "message": message}), flush=True)


def main():
    start, stop = begin()
    widgets = [widget["settings"] for widget in start["widgets"]]
    screen, stops, loaded, wait = Screen(), None, None, 0
    while not stop.wait(wait):
        try:
            stops = stops or arrivals.load_stops()
            wanted = {stops[number] for one in widgets if (number := one["stop"].strip()) in stops}
            rows = {place: arrivals.load_rows(place) for place in wanted}
            now = datetime.now(arrivals.KST)
            screen.show([show(one, stops, rows, now) for one in widgets])
            loaded, wait = time.monotonic(), REFRESH if moving(rows) else QUIET
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"andong-bus: {exc!r}", file=sys.stderr)
            wait = RETRY
            if loaded is None or time.monotonic() - loaded > STALE:
                fail("버스 정보를 불러오지 못했습니다")
                screen = Screen()  # Send everything again afterwards, because only that ends the error.


if __name__ == "__main__":
    main()
