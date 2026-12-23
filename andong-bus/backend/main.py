"""The next buses at a stop in Andong, in the themes of the clock."""

import http.client
import json
import re
import sys
import time
from datetime import datetime

import arrivals
import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import set_fonts

ROWS = 4
REFRESH = 15
QUIET = 60  # While no bus is on its way.
RETRY = 15
STALE = 90  # Older arrivals would send people to buses that have left.


def wide(value):
    """About how many times its size a text is wide. Korean letters are square."""
    return sum(0.94 if char >= "가" else 0.32 if char in " :-.()·" else 0.64 for char in value)


def shrink(value, width, largest):
    return min(largest, width / max(wide(value), 1))


def line(theme, bus, y):
    route, ink, quiet = theme.row_colors(bus.soon)
    size, when = shrink(bus.route, 18, 7.6), shrink(bus.when, 22, 7.6)
    middle = y + 5.8
    # Where the bus is comes first. Where it ends only tells apart buses with the same number.
    place = bus.at or bus.toward
    note = bus.note or " · ".join(filter(None, (bus.left, bus.toward if bus.at else "")))
    return [
        theme.row(3.5, y, 93, 11.6, bus.soon, (27, 69)),
        theme.text(bus.route, size, 6.5, middle - size / 2, route, 700),
        theme.text(place, max(3.4, shrink(place, 40, 5)), 28.5, middle - (4.7 if note else 2.5), ink, 500, w=40),
        note and theme.text(note, max(3.2, shrink(note, 40, 4)), 28.5, middle + 0.9, quiet, 500, w=40),
        theme.right(bus.when, when, 93.5, middle - when / 2, *((quiet, 500) if bus.waiting else (ink, 700))),
    ]


def tall_line(theme, bus, y):
    """In two rows: the route and the time, and below them where the bus is."""
    route, ink, quiet = theme.row_colors(bus.soon)
    size, when = shrink(bus.route, 40, 9.6), shrink(bus.when, 40, 9.6)
    place, note = bus.at or bus.toward, bus.note or bus.left
    start = 8 + wide(bus.route) * size + 2.5
    room = 92 - wide(bus.when) * when - 2.5 - start
    # Between the route and the time is where it ends, or how far away it is if a long stop needs the row below.
    above = bus.toward if bus.at else ""
    if wide(place) * 6 > 84 - wide(note) * 6 - 2.5 and wide(note) * 6 <= room:
        above, note = note, ""
    left = 84 - (wide(note) * 6 + 2.5 if note else 0)
    return [
        theme.row(4, y, 92, 21.5, bus.soon),
        theme.text(bus.route, size, 8, y + 2.4, route, 700),
        above and wide(above) * 6 <= room and theme.text(above, 6, start, y + 5, quiet, 500),
        theme.right(bus.when, when, 92, y + 2.4, *((quiet, 500) if bus.waiting else (ink, 700))),
        theme.text(place, max(6, shrink(place, left, 6.8)), 8, y + 13, ink, 500, w=left),
        note and theme.right(note, 6, 92, y + 13.4, quiet, 500),
    ]


def draw(settings, title, content, now, tall=False):
    """The content is a list of buses, or a text that says why there is none."""
    theme = nookboard_themes.get(settings["theme"])
    if tall:
        parts = [theme.text(title, shrink(title, 88, 8.4), 6, 4.5, weight=700)]
        one, x, width, top, step, size = tall_line, 4, 92, 17, 23.5, 8
    else:
        parts = [theme.text(title, shrink(title, 70, 6.4), 5, 3.6, weight=700),
                 theme.right("HH:mm", 6.4, 95, 3.6, theme.quiet, 600, clock=True)]
        one, x, width, top, step, size = line, 3.5, 93, 13.5, 13, 5.4
    if isinstance(content, str):
        parts.append(theme.text(content, size, 5, 2 * top + 1, w=90, align="center", wrap=True, line=1.2))
    else:
        parts += [one(theme, bus, top + i * step) for i, bus in enumerate(content[:ROWS])]
    view = theme.page(theme.rules(x, top - 1, width, step, ROWS), *parts, hour=now.hour, tall=tall)
    return set_fonts(view, {"text": theme.font if settings["font"] == "body" else settings["font"]})


def routes(settings):
    return set(re.split(r"[,\s]+", settings["routes"].strip())) - {""}


def show(settings, stops, rows, now, tall=False):
    """The view of one widget."""
    number = settings["stop"].strip()
    if not number:
        return draw(settings, "안동 버스", "위젯 설정에서 정류장을 고르세요", now, tall)
    stop = stops.get(number)
    if stop is None:
        return draw(settings, "안동 버스", f"{number}번 정류장을 찾을 수 없습니다", now, tall)
    buses = arrivals.read_buses(rows[stop], routes(settings), now)
    return draw(settings, settings["name"].strip() or stop.name, buses or "도착 예정인 버스가 없습니다", now, tall)


def moving(rows):
    """Whether any bus is on its way to one of the stops."""
    return any(re.search(r"도착|분\s*후", row["provideType"] or "") for found in rows.values() for row in found)


def fail(message):
    print(json.dumps({"type": "error", "message": message}), flush=True)


def main():
    start, stop = begin()
    widgets = [(widget["settings"], widget.get("columns", 1) > 1) for widget in start["widgets"]]
    screen, stops, loaded, wait = Screen(), None, None, 0
    while not stop.wait(wait):
        try:
            stops = stops or arrivals.load_stops()
            wanted = {stops[number] for one, _ in widgets if (number := one["stop"].strip()) in stops}
            rows = {place: arrivals.load_rows(place) for place in wanted}
            now = datetime.now(arrivals.KST)
            screen.show([show(one, stops, rows, now, tall) for one, tall in widgets])
            loaded, wait = time.monotonic(), REFRESH if moving(rows) else QUIET
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"andong-bus: {exc!r}", file=sys.stderr)
            wait = RETRY
            if loaded is None or time.monotonic() - loaded > STALE:
                fail("버스 정보를 불러오지 못했습니다")
                screen = Screen()  # Send everything again afterwards, because only that ends the error.


if __name__ == "__main__":
    main()
