"""The weather of the next hours and days, and the air quality, in the themes of the clock."""

import json
import sys
import time

import forecast
from nookboard_plugin import GLYPHS, SKY, Screen, begin, column, flap, row, text
from nookboard_weather import place

REFRESH = 15 * 60
RETRY = 60
STALE = 2 * 60 * 60
CREDIT = "Open-Meteo · CC BY 4.0"
AIR_CREDIT = "Open-Meteo · CAMS · CC BY 4.0"
WET = 30  # From this chance of rain on, it stands out.


class Look:
    """One widget: the forecast, and the colors and fonts of its theme."""

    def __init__(
        self, settings, report, ink, quiet, accent, track, alarm, stroke=1.6, font="body", bold=600,
        page=None, cards=(None, None), number=None,
    ):
        self.report = report
        self.ink, self.quiet, self.accent, self.track, self.alarm = ink, quiet, accent, track, alarm
        self.stroke, self.bold = stroke, bold
        self.font = font if settings["font"] == "body" else settings["font"]
        self.page, self.cards = page or {}, cards
        self.number = number or plain_number

    def text(self, value, size, **more):
        return text(value, size, **{"color": self.ink, "font": self.font} | more)

    def label(self, value, size, **more):
        return self.text(value, size, **{"color": self.quiet} | more)

    def icon(self, paths, size, **more):
        return {
            "type": "icon", "size": size, "paths": paths, "color": self.ink, "accent": self.accent,
            "stroke": self.stroke, **more,
        }

    def rain(self, chance, size, **more):
        style = {"color": self.accent, "weight": self.bold} if chance >= WET else {"color": self.quiet}
        return self.text(f"{chance}%", size, **style | more)

    def card(self, index, content, **more):
        """A part of the page. Only some themes give it a background."""
        color = self.cards[index]
        return column(content, justify="center", **{"bg": color, "radius": 6, "pad": [3, 0]} if color else {}, **more)


def plain_number(look, value):
    return look.text(f"{value}°", 15, weight=look.bold, spacing=-0.03, line=1)


def dot_number(look, value):
    # The glyphs have no minus sign.
    digits = {"type": "dots", "value": f"{min(99, abs(value))}", "glyphs": GLYPHS, "color": look.ink}
    digits["w"] = 8 * len(digits["value"])
    minus = look.text("−", 9, line=1, weight=700, cross="center") if value < 0 else None
    return row(minus, digits, look.text("°", 9, color=look.alarm, weight=700, line=1), gap=0.6, align="start")


def flip_number(look, value):
    number = look.text(f"{value}°", 13 if value > -10 else 11, color="#f7f5ef", weight=700, spacing=-0.03, line=1)
    return flap(number, 17, w=25)


def air_line(look, name, air):
    value = look.text(
        f"{air['grade']} {air['value']}", 4.4, weight=look.bold, color=look.alarm if air["bad"] else look.ink
    )
    return row(look.label(name, 4), value, justify="between", align="baseline", gap=2)


def today(look):
    report, first = look.report, look.report["days"][0]
    now = row(
        look.icon(report["icon"], 14), look.number(look, report["now"]),
        gap=2, align="center",
    )
    facts = [
        row(look.label("최고/최저", 4), look.text(f"{first['high']}°/{first['low']}°", 4.4, weight=look.bold),
            justify="between", align="baseline"),
        row(look.label("체감", 4), look.text(f"{report['feels']}°", 4.4, weight=look.bold),
            justify="between", align="baseline"),
    ]
    facts += [air_line(look, name, air) for name, air in (report["air"] or {}).items()]
    hours = [
        column(
            look.label(hour["name"], 4, align="center"), row(look.icon(hour["icon"], 8), justify="center"),
            look.text(f"{hour['degrees']}°", 5, weight=look.bold, align="center"),
            look.rain(hour["rain"], 3.8, align="center"), gap=0.8, grow=1,
        )
        for hour in report["hours"]
    ]
    head = row(row(now, grow=1, justify="center"), column(*facts, gap=0.8, w=38), gap=3, align="center")
    return column(
        look.card(0, head, grow=1), look.card(1, row(*hours), grow=1),
        look.label(AIR_CREDIT if report["air"] else CREDIT, 2.6, align="right"), gap=1.6,
    )


def span(look, day, low, high):
    """Where the temperatures of a day lie within those of all days."""
    width = max(1, high - low)
    before, inside, after = (day["low"] - low) / width, (day["high"] - day["low"]) / width, (high - day["high"]) / width
    parts = [
        row(grow=before) if before > 0 else None, row(bg=look.accent, radius=1, h=2, grow=max(0.06, inside)),
        row(grow=after) if after > 0 else None,
    ]
    return row(*parts, bg=look.track, radius=1, h=2, grow=1)


def week(look):
    days = look.report["days"]
    low, high = min(day["low"] for day in days), max(day["high"] for day in days)
    rows = [
        row(
            look.text(day["name"], 5, weight=look.bold, w=11), look.icon(day["icon"], 8.5),
            look.rain(day["rain"], 4.2, w=13, align="right"), look.label(f"{day['low']}°", 5, w=12, align="right"),
            span(look, day, low, high), look.text(f"{day['high']}°", 5, weight=look.bold, w=11, align="right"),
            gap=2, align="center",
        )
        for day in days
    ]
    return column(
        look.card(0, column(*rows, justify="evenly", grow=1), grow=1), look.label(CREDIT, 2.6, align="right"), gap=1.2,
    )


WIDGETS = {"today": today, "week": week}
THEMES = {
    "basic": {"ink": "fg", "quiet": "muted", "accent": "fg", "track": "#7f7f7f4d", "alarm": "#ff8a80"},
    "standby": {
        "ink": "#fff", "quiet": "#a1a1a6", "accent": "#ff9f0a", "track": "#2c2c2e", "alarm": "#ff6961", "bold": 700,
        "page": {"bg": "#000"},
    },
    "material": {
        "ink": "#051f23", "quiet": "#3f484a", "accent": "#006876", "track": "#a9ccd2", "alarm": "#ba1a1a",
        "stroke": 1.9, "font": "square", "bold": 800, "page": {"bg": "#f5fafb"}, "cards": ("#cde7ec", "#dae2ff"),
    },
    "fluent": {
        "ink": "#242424", "quiet": "#616161", "accent": "#0f6cbd", "track": "#e0e0e0", "alarm": "#c50f1f",
        "stroke": 1.3, "page": {"bg": "#fff", "radius": 2.4, "shadow": True},
    },
    "dot": {
        "ink": "#fff", "quiet": "#a3a3a3", "accent": "#ff4538", "track": "#262626", "alarm": "#ff4538", "stroke": 1.5,
        "font": "tech", "bold": 700, "page": {"bg": "#000"}, "number": dot_number,
    },
    "flip": {
        "ink": "#1d1b16", "quiet": "#3d3414", "accent": "#1d1b16", "track": "#c99420", "alarm": "#8f1408",
        "stroke": 1.9, "font": "tech", "bold": 700, "page": {"bg": "#f2b632"}, "number": flip_number,
    },
}


def draw(widget, settings, report):
    look = Look(settings, report, **THEMES[settings["theme"]])
    page = WIDGETS[widget](look) | {"pad": [4, 3], **look.page}
    return column(page | {"grow": 1}, bg=SKY, pad=3) if settings["theme"] == "fluent" else page


def fail(message):
    print(json.dumps({"type": "error", "message": message}), flush=True)


def main():
    start, stop = begin()
    widgets, spot = start["widgets"], place(start["settings"])
    if spot is None:
        fail("공통 설정에서 지역의 위도와 경도를 입력하세요")
        stop.wait()
        return
    air = any(widget["widget"] == "today" for widget in widgets)
    screen, loaded, wait = Screen(), None, 0
    while not stop.wait(wait):
        try:
            report = forecast.load(spot, air)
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
