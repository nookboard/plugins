"""The weather of the next hours and days, in the themes of the clock."""

import json
import sys
import time

import forecast
from nookboard_plugin import Screen, begin
from nookboard_scene import (
    BOARD, CREAM, DIM, RED, UNLIT, YELLOW, center, cookie, credit, disc, discs, dot_number, dot_picture, dot_width, fit,
    flap, hills, kind, name, page, panel, picture, ribbons, right, ring, set_fonts, shapes, sky, stroke, words,
)
from nookboard_weather import icon, place

REFRESH = 15 * 60
RETRY = 60
STALE = 2 * 60 * 60
WET = 30  # From this chance of rain or snow on, it is shown.
WAVES = {"stops": [[0, "#eaf3ff"], [1, "#c4dcfb"]], "angle": 135}


class Now:
    """What the widget for today shows."""

    def __init__(self, report):
        today = report["days"][0]
        self.degrees, self.hours = report["now"], report["hours"]
        self.code, self.day = report["code"], report["day"]
        self.kind, self.name = kind(self.code, self.day), name(self.code)
        self.high, self.low = f"최고 {today['high']}°", f"최저 {today['low']}°"
        self.range = f"{self.high}  {self.low}"
        self.rain = f"강수 {report['rain']}%" if report["rain"] >= WET else None
        self.state = f"{self.name}  {self.rain}" if self.rain else self.name


def number(value, width, largest, x, y, color, weight, mark="°"):
    """The temperature. A long one is smaller, but stays on the same line."""
    size = fit(f"{value}{mark}", width, largest)
    return words(f"{value}{mark}", size, x, y + (largest - size) * 0.8, color, weight, spacing=-0.05)


def sign(code, day, size, x, y, color, accent):
    """A line icon."""
    node = {"type": "icon", "size": size, "paths": icon(code, day), "color": color, "accent": accent, "stroke": 1.2}
    return {"type": "column", "at": [0, 0], "pad": [x, y], "children": [node]}


def wet(day, size, x, y, color, place=center, weight=700):
    return place(f"{day['rain']}%", size, x, y, color, weight) if day["rain"] >= WET else None


# Today

def plain_today(now):
    ink, quiet, accent = "#f2f4f5", "#a3adb5", "#ffb454"
    values = [hour["degrees"] for hour in now.hours]
    step = min(1.5, 8 / max(1, max(values) - min(values)))
    points = [(10 + i * 20, 45 + (max(values) - value) * step) for i, value in enumerate(values)]
    return page(
        "#101418", number(now.degrees, 58, 28, 5, 1, ink, 300), sign(now.code, now.day, 20, 74, 2, ink, accent),
        words(now.range, 5.2, 6, 29.5, quiet, 500), right(now.state, 5.6, 95, 23.5, ink),
        shapes("#4a555e", stroke(points, 0.9)), shapes(accent, disc(*points[0], 1.6)),
        shapes(ink, *(disc(*point, 1.1) for point in points[1:])),
        [center(f"{value}°", 5.4, x + 0.5, y - 7.6, ink) for (x, y), value in list(zip(points, values))[1:]],
        [center(hour["name"], 4.6, x, 56.8, quiet, 500) for (x, _), hour in zip(points, now.hours)],
        credit(quiet),
    )


def poster_today(now):
    return page(
        "#1746ff", number(now.degrees, 66 if now.degrees > -10 else 68, 62, 0, 1, "#fff", 900, ""),
        picture(now.kind, 84.5, 11, 0.95, white="#a9c6ff", drops="#fff"),
        right(now.name, 9 if len(now.name) < 4 else 5.8, 96, 27, weight=800), right(now.high, 5.2, 96, 40, weight=700),
        right(now.low, 5.2, 96, 47, weight=700),
        now.rain and right(now.rain, 5.2, 96, 54, "#d9e3ff", 700), credit("#d9e3ff"),
    )


def petal_today(now):
    ink, blue = "#0b2a55", "#0b3a75"
    return page(
        "#bfe3ff", shapes(blue, *cookie(23, 22, 19.5)), picture(now.kind, 23, 20.5, 0.98),
        number(now.degrees, 48, 28, 48.5, 1, ink, 800), words(now.range, 5, 49.5, 30.5, blue, 700),
        words(now.state, 5, 49.5, 37, blue, 700),
        [(
            panel(3 + i * 23.8, 45, 22.4, 16, "#fff" if i else "#ffd45c", 8),
            center(hour["name"], 4.6, 14.2 + i * 23.8, 47, blue, 700),
            center(f"{hour['degrees']}°", 6.8, 14.8 + i * 23.8, 52.6, ink, 800),
        ) for i, hour in enumerate(now.hours[1:])],
        credit(blue),
    )


def wave_today(now):
    ink, quiet, blue = "#0b2545", "#33517a", "#0f5fc2"
    return page(
        WAVES, ribbons(84, 6, 0.8), number(now.degrees, 52, 27, 4.5, 0.5, ink, 600),
        picture(now.kind, 80, 14, 1.1, drops="#fff"), words(now.state, 5.4, 5.5, 28, ink, 700),
        words(now.range, 5, 5.5, 34.5, quiet), panel(4, 41.5, 92, 19.5, "#ffffffd9", 2),
        [(
            center(hour["name"], 4.6, 13.2 + i * 18.4, 44.3, quiet),
            center(f"{hour['degrees']}°", 6.8, 13.8 + i * 18.4, 51.3, ink if i else blue, 700),
        ) for i, hour in enumerate(now.hours)],
        credit(ink),
    )


def pixel_today(now):
    value = str(now.degrees)
    pitch = min(3.6, 42 / dot_width(value))
    wide = dot_width(value) * pitch
    return page(
        "#000", dot_number(value, wide, 5, 4), shapes(RED, ring(5 + wide + 4.5, 7, 2.2, 1.6)),
        dot_picture(now.kind, 62, 3, 3.3), words(now.state, 5.4, 5, 32.5, weight=700),
        words(now.range, 5, 5, 39, DIM, 500),
        [(
            center(f"{hour['degrees']}°", 6.4, 11 + i * 19.5, 48, "#fff" if i else RED),
            center(hour["name"], 4.6, 10.5 + i * 19.5, 56, DIM, 500),
        ) for i, hour in enumerate(now.hours)],
        credit(DIM),
    )


def airport_today(now):
    value = f"{now.degrees}°"
    wide = (57 - 1.2 * (len(value) - 1)) / len(value)
    return page(
        BOARD,
        [flap(char, min(28, wide * 1.5), 4 + i * (wide + 1.2), 4, wide, 31, YELLOW if char == "°" else CREAM)
         for i, char in enumerate(value)],
        flap(now.name, 7.4, 63, 4, 33, 9.6, YELLOW), flap(f"{now.high[3:]} / {now.low[3:]}", 5.8, 63, 14.8, 33, 9.6),
        flap(now.rain or "강수 없음", 5.8, 63, 25.6, 33, 9.4),
        [(
            center(hour["name"], 4.6, 12.7 + i * 18.6, 38, "#c9c2b0"),
            flap(f"{hour['degrees']}°", 6.8, 4 + i * 18.6, 44.8, 17.4, 16, CREAM if i else YELLOW),
        ) for i, hour in enumerate(now.hours)],
        credit("#c9c2b0"),
    )


def window_today(now):
    clear = now.kind in ("sun", "moon", "partly")
    colors, ground = sky(("day" if now.day else "night") if clear else ("grey" if now.day else "dark"))
    flakes = (73, 32), (82, 35), (91, 31), (66, 39), (95, 39), (78, 41), (88, 42)
    return page(
        colors, picture(now.kind, 82, 15, 1.15, sun="#ffe9a8", drops="#fff"),
        now.kind == "snow" and shapes("#fff", *(disc(x, y, 0.8) for x, y in flakes)) or None,
        number(now.degrees, 62, 32, 4, 1.5, "#fff", 600), words(now.state, 5.8, 6, 34, weight=700),
        words(now.range, 5.2, 6, 41), panel(-50, 48.5, 200, 18.2, ground[1]),
        [(
            center(f"{hour['degrees']}°", 6, 10.6 + i * 20, 50.2, weight=700),
            center(hour["name"], 4.6, 10 + i * 20, 57.2, "#e3eefb"),
        ) for i, hour in enumerate(now.hours)],
        credit("#e3eefb"), anchor=1,
    )


# The next days

def plain_week(days):
    ink, quiet, accent = "#f2f4f5", "#a3adb5", "#ffb454"
    top = max(day["high"] for day in days)
    step = 24 / max(8, top - min(day["low"] for day in days))
    parts = []
    for i, day in enumerate(days):
        x, high, low = 10 + i * 20, 19 + (top - day["high"]) * step, 19 + (top - day["low"]) * step
        parts += [
            center(day["name"], 5.4, x, 3, ink if i else accent),
            shapes("#5b6872" if i else accent, stroke([(x, high), (x, low)], 3.4)),
            center(f"{day['high']}°", 5.4, x + 0.6, high - 8.4, ink),
            center(f"{day['low']}°", 5, x + 0.6, low + 3.2, quiet, 500), wet(day, 4.6, x, 56.5, "#8fc4ff"),
        ]
    return page("#101418", parts, credit(quiet))


def poster_week(days):
    colors = (("#ff5a36", "#0a0a0c"), ("#ffb800", "#0a0a0c"), ("#1746ff", "#fff"), ("#8b3fe8", "#fff"),
              ("#15b886", "#0a0a0c"))
    parts = [panel(-50, 0, 60, 66.7, colors[0][0]), panel(90, 0, 60, 66.7, colors[-1][0])]
    for i, (day, (color, ink)) in enumerate(zip(days, colors)):
        x = 10 + i * 20
        parts += [
            panel(i * 20, 0, 20.3, 66.7, color), center(day["name"], 6.4, x, 4, ink, 800),
            picture(kind(day["code"]), x, 19.5, 0.56, ink, ink, ink),
            center(f"{day['high']}°", fit(f"{day['high']}°", 15.5, 12.5), x + 1, 31, ink, 900, spacing=-0.05),
            center(f"{day['low']}°", 7, x + 0.8, 46, ink, 700), wet(day, 5, x, 55.5, ink),
        ]
    return page("#0a0a0c", parts, credit("#0a0a0c", 2))


def petal_week(days):
    blue, parts = "#0b3a75", []
    for i, day in enumerate(days):
        x, first = 11.5 + i * 19.25, i == 0
        parts += [
            panel(x - 8.6, 3, 17.2, 58.5, blue if first else "#fff", 8.6),
            center(day["name"], 5.4, x, 7, "#fff" if first else blue, 800),
            shapes("#ffd45c" if first else "#bfe3ff", *cookie(x, 21.5, 7.2, 8)),
            picture(kind(day["code"]), x, 21, 0.42, blue, "#d9421f", blue),
            center(f"{day['high']}°", fit(f"{day['high']}°", 13, 8.4), x + 0.8, 32, "#fff" if first else "#0b2a55", 800),
            center(f"{day['low']}°", 5.8, x + 0.6, 42.5, "#bfe3ff" if first else "#3f6596", 700),
            wet(day, 4.6, x, 51, "#ffd45c" if first else "#1a62d8"),
        ]
    return page("#bfe3ff", parts, credit(blue))


def wave_week(days):
    ink, quiet, blue = "#0b2545", "#33517a", "#0f5fc2"
    low, high = min(day["low"] for day in days), max(day["high"] for day in days)
    parts = [ribbons(88, 66, 1.1), panel(4, 3.5, 92, 58.5, "#ffffffe6", 2)]
    for i, day in enumerate(days):
        y = 6.5 + i * 11.2
        start, end = (60.5 + (day[key] - low) / max(1, high - low) * 16 for key in ("low", "high"))
        parts += [
            panel(8, y - 1.8, 84, 0.25, "#b9cfec") if i else None, words(day["name"], 5.4, 8, y + 1.2, ink, 700),
            picture(kind(day["code"]), 24.5, y + 3.6, 0.4, "#5d86bd", "#f2a100", "#2f7df0"),
            wet(day, 4.6, 43.5, y + 1.7, blue, right), right(f"{day['low']}°", 5.4, 57.5, y + 1.2, quiet),
            shapes("#c9daf0", stroke([(60.5, y + 4), (76.5, y + 4)], 2.2)),
            shapes(blue, stroke([(start, y + 4), (end, y + 4)], 2.2)),
            right(f"{day['high']}°", 5.4, 92.5, y + 1.2, ink, 700),
        ]
    return page(WAVES, parts, credit(ink, 5.5))


def pixel_week(days):
    low, high = min(day["low"] for day in days), max(day["high"] for day in days)
    rows, parts, groups = 9, [], {UNLIT: [], "#fff": [], RED: []}
    for i, day in enumerate(days):
        x = 10 + i * 20
        first, last = (round((high - day[key]) / max(1, high - low) * (rows - 1)) for key in ("high", "low"))
        for j in range(rows):
            color = UNLIT if not first <= j <= last else "#fff" if i else RED
            groups[color] += [(x + side * 3, 19.5 + j * 3) for side in (-1, 0, 1)]
        parts += [
            center(day["name"], 5.4, x, 3, "#fff" if i else RED), center(f"{day['high']}°", 5.8, x + 0.6, 10),
            center(f"{day['low']}°", 5.4, x + 0.6, 47.5, DIM, 500), wet(day, 4.8, x, 55.5, "#fff"),
        ]
    return page("#000", [shapes(color, *discs(points, 1.2)) for color, points in groups.items()], parts, credit(DIM))


def airport_week(days):
    parts = []
    for i, day in enumerate(days):
        y = 3.5 + i * 11.8
        state = name(day["code"])
        if day["rain"] >= WET:
            state = f"{state if len(state) < 3 else '강수'} {day['rain']}%"
        parts += [
            flap(day["name"], 5.8, 4, y, 14, 10.8, CREAM if i else YELLOW), flap(state, 5.2, 19, y, 29.5, 10.8),
            picture(kind(day["code"]), 55, y + 5.4, 0.42, CREAM, YELLOW, "#b9d4ff"),
            flap(f"{day['low']}°", 6.2, 62, y, 16.4, 10.8, "#b9d4ff"), flap(f"{day['high']}°", 6.2, 79.6, y, 16.4, 10.8),
        ]
    return page(BOARD, parts, credit("#c9c2b0"))


def window_week(days):
    colors, ground = sky("day")
    parts = []
    for i, day in enumerate(days):
        x = 10 + i * 20
        parts += [
            center(day["name"], 5.8, x, 4, weight=700), picture(kind(day["code"]), x, 18.5, 0.6, sun="#ffe9a8", drops="#fff"),
            center(f"{day['high']}°", fit(f"{day['high']}°", 15.5, 9), x + 1, 28.5, weight=700),
            center(f"{day['low']}°", 6, x + 0.7, 39, weight=600), wet(day, 5, x, 55.5, "#fff"),
        ]
    return page(colors, hills(*ground, 49), parts, credit("#ffffffd9"), anchor=1)


THEMES = {  # And the font each one uses unless another is chosen.
    "plain": (plain_today, plain_week, "body"), "poster": (poster_today, poster_week, "body"),
    "petal": (petal_today, petal_week, "body"), "wave": (wave_today, wave_week, "body"),
    "pixel": (pixel_today, pixel_week, "tech"), "airport": (airport_today, airport_week, "tech"),
    "window": (window_today, window_week, "body"),
}


def draw(widget, settings, report):
    today, week, font = THEMES[settings["theme"]]
    view = today(Now(report)) if widget == "today" else week(report["days"])
    return set_fonts(view, {"text": font if settings["font"] == "body" else settings["font"]})


def fail(message):
    print(json.dumps({"type": "error", "message": message}), flush=True)


def main():
    start, stop = begin()
    widgets, spot = start["widgets"], place(start["settings"])
    if spot is None:
        fail("공통 설정에서 지역의 위도와 경도를 입력하세요")
        stop.wait()
        return
    screen, loaded, wait = Screen(), None, 0
    while not stop.wait(wait):
        try:
            report = forecast.load(spot)
            screen.show([draw(widget["widget"], widget["settings"], report) for widget in widgets])
            loaded, wait = time.monotonic(), REFRESH
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            print(f"weather: {exc}", file=sys.stderr)
            wait = RETRY
            if loaded is None or time.monotonic() - loaded > STALE:
                fail("날씨를 불러오지 못했습니다")
                screen = Screen()  # Send everything again afterwards, because only that ends the error.


if __name__ == "__main__":
    main()
