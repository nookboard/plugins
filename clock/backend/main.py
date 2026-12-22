"""Digital clocks in several themes, with the weather if wanted. The core keeps the time itself running."""

import math
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import weather
from nookboard_plugin import Screen, begin
from nookboard_scene import (
    BOARD, DIM, RED, YELLOW, around, center, cookie, credit, disc, dot_number, dot_picture, flap, hills, kind, name,
    page, panel, picture, ribbons, right, set_fonts, shapes, sky, stroke, words,
)
from nookboard_weather import icon

REFRESH = 15 * 60  # After a failure, it is tried again every minute.
STALE = 2 * 60 * 60
DATE = "M월 D일"


class Look:
    """One clock: what it shows."""

    def __init__(self, settings, now, report):
        self.now, self.seconds, self.half = now, settings["seconds"], settings["hour12"]
        self.report = report if isinstance(report, dict) else None
        self.hour = "hh" if self.half else "HH"
        self.time = f"{self.hour}:mm"
        self.day = "dddd A" if self.half else "dddd"
        self.date = f"{DATE} {self.day}"

    @property
    def weather(self):
        return f"{self.report['now']}° {name(self.report['code'])}"

    def picture(self, *place, **colors):
        return picture(kind(self.report["code"], self.report["day"]), *place, **colors)


def digits(form, size, x, y, color, weight=600, spacing=-0.045, place=words):
    return place(form, size, x, y, color, weight, "time", True, spacing)


def date(form, size, x, y, color, weight=600, place=words):
    return place(form, size, x, y, color, weight, clock=True)


def plain(look):
    y = 4 if look.report else 7
    parts = [digits(look.time, 36, 50, y, "#f2f4f5", 500, place=center),
             date(look.date, 6.2, 6, y + 41 if look.report else 53, "#f2f4f5", 500)]
    if look.seconds:
        parts.append(digits("ss", 12, 94, 44 if look.report else 50, "#ffb454", place=right))
    if look.report:
        paths = icon(look.report["code"], look.report["day"])
        sign = {"type": "icon", "size": 9, "paths": paths, "color": "#f2f4f5", "accent": "#ffb454"}
        parts += [{"type": "column", "at": [0, 0], "pad": [6, 53], "children": [sign]}]
        parts += [words(look.weather, 6.2, 17, 54.6, "#ffb454"), credit("#a3adb5")]
    return page("#101418", parts)


def poster(look):
    parts = [
        digits(look.hour, 51, 2, -5, "#ff5a36", 900, -0.07), digits("mm", 51, 35, 20.5, "#ffb3c7e0", 900, -0.07),
        date(DATE, 6, 96, 5.5, "#fff", 700, right), date(look.day, 6, 96, 13, "#fff", 700, right),
    ]
    if look.seconds:
        parts.append(digits("ss", *((10.5, 4.5, 39.8) if look.report else (20, 4.5, 44)), "#fff", 800))
    if look.report:
        size = 5.6 if look.seconds else 8
        parts += [
            words(f"{look.report['now']}°", size, 4.5, 55.2 - size, weight=800),
            words(name(look.report["code"]), 5, 5, 56.8, "#c9c9ce", 700), credit("#c9c9ce", 5),
        ]
    return page("#0a0a0c", parts)


def petal(look):
    x, y, ink, paper = 32, 33.3, "#4a2a9c", "#cdbdff"
    minute = look.now.minute / 60 * math.tau
    hour = (look.now.hour % 12 + look.now.minute / 60) / 12 * math.tau
    marks = [disc(*around(x, y, 23, i * math.tau / 12), 0.8 if i % 3 else 1.5) for i in range(12)]
    parts = [
        shapes("#cdbdff", *cookie(x, y, 29, 12)), shapes(ink, *marks),
        shapes(ink, stroke([(x, y), around(x, y, 12.5, hour)], 5.4)),
        shapes("#d9421f", stroke([(x, y), around(x, y, 18.5, minute)], 3.4)), shapes(paper, disc(x, y, 1.1)),
    ]
    high = 0 if look.report else 3
    parts += [
        digits(look.hour, 24, 65.5, 2 + high, "#fff", 800), digits("mm", 24, 65.5, 22.5 + high, "#ff9d82", 800),
        date(DATE + " ddd", 5.2, 66, 46 + high, paper, 700),
    ]
    if look.half:
        parts.append(date("A", 5.2, 2.5, 2.5, paper, 700))
    if look.seconds:
        parts += [shapes("#ffd45c", *cookie(x, y + 14.5, 7, 8)),
                  digits("ss", 6.8, x, y + 11.1, "#23104a", 800, 0, center)]
    if look.report:
        parts += [words(look.weather, 5.2 if len(look.weather) < 7 else 4.5, 66, 53.5, "#ffd45c", 700), credit(paper)]
    return page("#23104a", parts)


def wave(look):
    ink, quiet, blue, glass = "#0b2545", "#33517a", "#0f5fc2", "#ffffffd9"
    parts = [ribbons(86, 80, 0.95), date(look.date, 6, 6, 5, quiet), digits(look.time, 31, 4.5, 11, ink)]
    x = 5
    if look.report:
        parts += [
            panel(x, 47, 53, 13.5, glass, 2),
            look.picture(13, 53.2, 0.46, white="#5d86bd", sun="#f2a100", drops="#2f7df0"),
            words(f"{look.report['now']}°", 7.4, 20.8, 50, ink, 700),
            words(name(look.report["code"]), 5.2, 37.8, 51.2, quiet), credit(ink, 5.5),
        ]
        x = 60
    if look.seconds:
        parts += [panel(x, 47, 19, 13.5, glass, 2), digits("ss", 8.4, x + 9.5, 49.6, blue, 700, 0, center)]
    return page({"stops": [[0, "#eaf3ff"], [1, "#c4dcfb"]], "angle": 135}, parts)


def pixel(look):
    parts = [
        dot_number(look.hour, 45, 5, 4, clock=True), dot_number("mm", 45, 5, 35, clock=True),
        date(DATE, 6.2, 95, 5, "#fff", place=right), date(look.day, 6.2, 95, 13, RED, place=right),
    ]
    if look.seconds:
        parts.append(dot_number("ss", 30, 65, 25 if look.report else 42.5, RED, True))
    elif look.report:
        parts.append(dot_picture(kind(look.report["code"], look.report["day"]), 67.4, 23.5, 2.75))
    if look.report:
        parts += [right(look.weather, 6.2, 95, 53), credit(DIM)]
    return page("#000", parts)


def airport(look):
    tall, small = (37, 10) if look.report else (42, 13)
    size = 6.4 if look.report else 7
    y = 6.2 + tall
    cards = [("M월", 19), ("D일", 19), ("ddd", 13)] + ([("A", 16)] if look.half else [])
    parts = [
        flap(look.hour, 34, 4, 4, 45, tall, clock=True, font="time"),
        flap("mm", 34, 51, 4, 45, tall, clock=True, font="time"),
    ]
    x = 4
    for form, wide in cards:
        parts.append(flap(form, size, x, y, wide, small, YELLOW if form == "ddd" else "#f7f1e1", True))
        x += wide + 1.2
    if look.seconds:
        parts.append(flap("ss", size + 1.4, 79, y, 17, small, YELLOW, True, "time"))
    if look.report:
        parts += [
            flap(f"{look.report['now']}°", 6.4, 4, y + 11.2, 19, 8.6, YELLOW),
            flap(name(look.report["code"]), 5.6, 24.2, y + 11.2, 33.2, 8.6),
            look.picture(66, y + 14.8, 0.36, white="#f7f1e1", sun=YELLOW, drops="#b9d4ff"), credit("#c9c2b0"),
        ]
    return page(BOARD, parts)


def window(look):
    hour, what = look.now.hour, kind(look.report["code"]) if look.report else "sun"
    phase = "dawn" if 5 <= hour < 8 else "day" if 8 <= hour < 17 else "dusk" if 17 <= hour < 19 else "night"
    if what in ("cloud", "fog", "rain", "snow", "storm"):
        phase = "dark" if phase == "night" else "grey"
    colors, ground = sky(phase)
    parts = []
    if phase == "night":
        stars = (58, 3, .3), (74, 15, .25), (50, 15, .3), (3, 20, .25), (97, 30, .3), (72, 5, .3), (97, 4, .25)
        parts += [shapes("#ffffffcc", *(disc(*star) for star in stars)), shapes("#ffffff14", disc(87, 10.5, 9)),
                  shapes("#fff3d6", disc(87, 10.5, 5.8))]
    elif phase in ("grey", "dark"):
        parts.append(picture(what, 87, 8.8, 0.62, drops="#fff"))
    else:
        x, y = (87, 10.5) if phase == "day" else (55, 52)  # Low between the hills, below the time.
        parts += [shapes("#ffffff26", disc(x, y, 9)), shapes("#ffe9a8", disc(x, y, 6))]
    parts += [hills(*ground, 52), date(look.date, 6.2, 6, 5.5, "#fff"),
              digits(look.time, 34.5, 50, 14, "#fff", place=center)]
    if look.report:
        parts += [words(look.weather, 6.2, 6, 55.6, weight=700), credit("#ffffffd9")]
    if look.seconds:
        parts.append(digits("ss", 7.4, 94, 54.6, "#ffe3b0", 700, 0, right))
    return page(colors, parts, anchor=1)


THEMES = {  # And the font each one uses unless another is chosen.
    "plain": (plain, "body"), "poster": (poster, "body"), "petal": (petal, "body"), "wave": (wave, "body"),
    "pixel": (pixel, "tech"), "airport": (airport, "tech"), "window": (window, "body"),
}


def fill_zone(node, zone):
    """Every time on the page is in the same time zone."""
    if "time" in node:
        node["zone"] = zone
    for child in node.get("children", ()):
        fill_zone(child, zone)


def draw(settings, zone, report, now):
    """The report is the weather, a text to show in its place, or None."""
    theme, font = THEMES[settings["theme"]]
    report = report if settings["weather"] else None
    view = theme(Look(settings, now, report))
    if isinstance(report, str):
        view["children"] += [{"type": "column", "bg": "#7a2e2e", "pad": [4, 2], "at": [None, 1], "children": [
            {"type": "text", "value": report, "size": 4.6, "color": "#fff", "align": "center", "wrap": True},
        ]}]
    if zone:
        fill_zone(view, zone)
    chosen = {role: font if settings[key] == "body" else settings[key]
              for role, key in (("time", "timeFont"), ("text", "dateFont"))}
    return set_fonts(view, chosen)


def main():
    start, stop = begin()
    common = start["settings"]
    clocks = [widget["settings"] for widget in start["widgets"]]
    screen = Screen()
    spot = weather.place(common)
    wanted = any(settings["weather"] for settings in clocks)
    report = None if spot else "공통 설정에서 날씨 지역의 위도와 경도를 입력하세요"
    loaded = following = wait = 0

    def show():
        now = datetime.now(ZoneInfo(common["timeZone"]) if common["timeZone"] else None)
        screen.show([draw(settings, common["timeZone"], report, now) for settings in clocks])
        return now

    show()  # Loading the weather can take a while.
    # The hands and the sky follow the time, so look again after every full minute.
    while not stop.wait(wait):
        if wanted and spot and time.monotonic() >= following:
            try:
                report = weather.load(spot)
                loaded, following = time.monotonic(), time.monotonic() + REFRESH
            except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                print(f"weather: {exc}", file=sys.stderr)
                if time.monotonic() - loaded > STALE:
                    report = None
        now = show()
        wait = 60.05 - now.second - now.microsecond / 1e6


if __name__ == "__main__":
    main()
