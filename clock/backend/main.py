"""Digital clocks in several themes, with the weather if wanted. The core keeps the time itself running."""

import math
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import nookboard_themes
import weather
from nookboard_plugin import Screen, begin
from nookboard_scene import (
    around, cookie, credit, disc, flap, kind, name, set_fonts, shapes, stroke,
)

REFRESH = 15 * 60  # After a failure, it is tried again every minute.
STALE = 2 * 60 * 60
DATE = "M월 D일"


class Look:
    """One clock: what it shows."""

    def __init__(self, settings, now, report):
        self.now, self.seconds, self.half = now, settings["seconds"], settings["hour12"]
        self.report = report if isinstance(report, dict) else None
        self.hour = "hh" if self.half else "HH"
        self.day = "dddd A" if self.half else "dddd"

    @property
    def weather(self):
        return f"{self.report['now']}° {name(self.report['code'])}"

    @property
    def kind(self):
        return kind(self.report["code"], self.report["day"]) if self.report else None


# For every theme

def plain_hour(node):
    """8:48 instead of 08:48, in a size at which 12:48 fits too. Stacked digits keep their zero, to stay in line."""
    [sign] = node["children"]
    sign["time"] = sign["time"].replace("hh", "h")
    return node


def wide(theme, look):
    """Hours and minutes on one line."""
    top = 16 if look.report or look.seconds else 24  # In the middle of what is left.
    return [
        theme.text(f"{DATE} {look.day}", 6.2, 6, 5, clock=True),
        plain_hour(theme.number(f"{look.hour}:mm", 5, top, 90, 28, clock=True, font="time")),
        look.report and [theme.weather(look.kind, 11.5, 56, 11), theme.text(look.weather, 6.2, 20, 53, weight=700)],
        look.seconds and theme.number("ss", 80, 51.5, 15, 8.5, theme.accent, True, "time"),
    ]


def stacked(theme, look):
    """The hours above the minutes."""
    parts = [
        theme.number(look.hour, 5, 4, 45, 28.7, clock=True, font="time"),
        theme.number("mm", 5, 35, 45, 28.7, clock=True, font="time"),
        theme.right(DATE, 6.2, 95, 5, clock=True), theme.right(look.day, 6.2, 95, 13, theme.accent, clock=True),
        look.report and theme.right(look.weather, 6.2, 95, 53),
    ]
    if look.seconds:
        parts.append(theme.number("ss", 65, 25 if look.report else 42.5, 30, 19.1, theme.accent, True, "time"))
    elif look.report:
        parts.append(theme.weather(look.kind, 81.15, 35.875, 27.5))
    return parts


def tall(theme, look):
    """For half of a screen."""
    return [
        theme.number(look.hour, 7, 6, 56, 32, clock=True, font="time"),
        theme.number("mm", 7, 43, 56, 32, clock=True, font="time"),
        look.seconds and theme.number("ss", 73, 60, 20, 15, theme.accent, True, "time"),
        look.report and theme.weather(look.kind, 82, 21, 22),
        theme.text(DATE, 8.6, 7, 81, clock=True), theme.right(look.day, 8.6, 93, 81, theme.accent, clock=True),
        look.report and theme.text(look.weather, 8.6, 7, 93),
    ]


# Clocks that only one theme has. They fill a whole screen.

def analog(theme, look):
    """The petals of the dial are the hours."""
    x, y, dark = 32, 33.3, theme.bg
    minute = look.now.minute / 60 * math.tau
    hour = (look.now.hour % 12 + look.now.minute / 60) / 12 * math.tau
    marks = [disc(*around(x, y, 23, i * math.tau / 12), 0.8 if i % 3 else 1.5) for i in range(12)]
    high = 0 if look.report else 3
    return [
        shapes(theme.ink, *cookie(x, y, 29, 12)), shapes(dark, *marks),
        shapes(dark, stroke([(x, y), around(x, y, 12.5, hour)], 5.4)),
        shapes(theme.hand, stroke([(x, y), around(x, y, 18.5, minute)], 3.4)), shapes(theme.ink, disc(x, y, 1.1)),
        theme.big(look.hour, 24, 65.5, 2 + high, "#fff"), theme.big("mm", 24, 65.5, 22.5 + high, theme.alarm),
        theme.text(DATE + " ddd", 5.2, 66, 46 + high, clock=True),
        look.half and theme.text("A", 5.2, 2.5, 2.5, clock=True),
        look.seconds and [shapes(theme.accent, *cookie(x, y + 14.5, 7, 8)),
                          theme.big("ss", 6.8, x - 4.4, y + 11.1, theme.on)],
        look.report and theme.text(look.weather, 5.2 if len(look.weather) < 7 else 4.5, 66, 53.5, theme.accent),
    ]


def overprint(theme, look):
    """The minutes are printed over the hours."""
    size = 5.6 if look.seconds else 8
    return [
        theme.big(look.hour, 51, 2, -5, theme.accent), theme.big("mm", 51, 35, 20.5, theme.over),
        theme.right(DATE, 6, 96, 5.5, clock=True), theme.right(look.day, 6, 96, 13, clock=True),
        look.seconds and theme.big("ss", *((10.5, 4.5, 39.8) if look.report else (20, 4.5, 44)), theme.ink),
        look.report and [theme.text(f"{look.report['now']}°", size, 4.5, 55.2 - size),
                         theme.text(name(look.report["code"]), 5, 5, 56.8, theme.quiet)],
    ]


def flaps(theme, look):
    """Every part of the date has its own flap."""
    tall, small = (37, 10) if look.report else (42, 13)
    size = 6.4 if look.report else 7
    y = 6.2 + tall
    cards = [("M월", 19), ("D일", 19), ("ddd", 13)] + ([("A", 16)] if look.half else [])
    parts = [flap(form, 34, x, 4, 45, tall, clock=True, font="time") for form, x in ((look.hour, 4), ("mm", 51))]
    x = 4
    for form, width in cards:
        parts.append(flap(form, size, x, y, width, small, theme.accent if form == "ddd" else theme.ink, True))
        x += width + 1.2
    if look.seconds:
        parts.append(flap("ss", size + 1.4, 79, y, 17, small, theme.accent, True, "time"))
    if look.report:
        parts += [
            flap(f"{look.report['now']}°", 6.4, 4, y + 11.2, 19, 8.6),
            flap(name(look.report["code"]), 5.6, 24.2, y + 11.2, 33.2, 8.6),
            theme.weather(look.kind, 66, y + 14.8, 7.2),
        ]
    return parts


OWN = {"petal": analog, "poster": overprint, "airport": flaps}


def fill_zone(node, zone):
    """Every time on the page is in the same time zone."""
    if "time" in node:
        node["zone"] = zone
    for child in node.get("children", ()):
        fill_zone(child, zone)


def draw(settings, zone, report, now, narrow=False):
    """The report is the weather, a text to show in its place, or None."""
    theme = nookboard_themes.get(settings["theme"])
    report = report if settings["weather"] else None
    look = Look(settings, now, report)
    face = tall if narrow else OWN.get(settings["theme"], wide if theme.wide else stacked)
    own = {"x": 5} if face is overprint else {}  # The minutes are in the usual corner.
    source = credit(theme.quiet, tall=narrow, **own) if look.report else None
    view = theme.page(face(theme, look), source, hour=now.hour, weather=look.kind, tall=narrow)
    if isinstance(report, str):
        view["children"] += [{"type": "column", "bg": "#7a2e2e", "pad": [4, 2], "at": [None, 1], "children": [
            {"type": "text", "value": report, "size": 4.6, "color": "#fff", "align": "center", "wrap": True},
        ]}]
    if zone:
        fill_zone(view, zone)
    chosen = {role: theme.font if settings[key] == "body" else settings[key]
              for role, key in (("time", "timeFont"), ("text", "dateFont"))}
    return set_fonts(view, chosen)


def main():
    start, stop = begin()
    common = start["settings"]
    clocks = [(widget["settings"], widget.get("columns", 1) > 1) for widget in start["widgets"]]
    screen = Screen()
    spot = weather.place(common)
    wanted = any(settings["weather"] for settings, _ in clocks)
    report = None if spot else "공통 설정에서 날씨 지역의 위도와 경도를 입력하세요"
    loaded = following = wait = 0

    def show():
        now = datetime.now(ZoneInfo(common["timeZone"]) if common["timeZone"] else None)
        screen.show([draw(settings, common["timeZone"], report, now, narrow) for settings, narrow in clocks])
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
