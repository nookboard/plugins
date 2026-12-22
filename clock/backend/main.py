"""Digital clocks in several themes, with the weather if wanted. The core keeps the time itself running."""

import sys
import time

import weather
from nookboard_plugin import GLYPHS, SKY, Screen, begin, box, column, flap, row, text

REFRESH = 15 * 60
RETRY = 60
STALE = 2 * 60 * 60
CREDIT = "Open-Meteo · CC\u00a0BY\u00a04.0"
DATE = "M월 D일 dddd"


class Look:
    """One clock: its settings, and the colors and fonts of its theme."""

    def __init__(self, settings, zone, report, ink, quiet, accent, stroke=1.6, font="body"):
        self.half, self.seconds = settings["hour12"], settings["seconds"]
        self.zone = {"zone": zone} if zone else {}
        self.report = report  # The weather, a text to show in its place, or None.
        self.ink, self.quiet, self.accent, self.stroke = ink, quiet, accent, stroke
        self.time_font, self.date_font = (
            font if settings[key] == "body" else settings[key] for key in ("timeFont", "dateFont")
        )
        self.hour = "hh" if self.half else "HH"
        self.form = f"{self.hour}:mm:ss" if self.seconds else f"{self.hour}:mm"

    def pick(self, plain, long, half, half_long):
        """The size of the time, depending on how much of it there is."""
        return (half_long if self.seconds else half) if self.half else (long if self.seconds else plain)

    def time(self, form, size, **more):
        more = {"color": self.ink, "font": self.time_font} | more
        return {"type": "text", "time": form, "size": size, **self.zone, **more}

    def date(self, size, **more):
        return self.time(DATE, size, **{"font": self.date_font} | more)

    def label(self, value, size, **more):
        return text(value, size, **{"color": self.quiet, "font": self.date_font} | more)

    def icon(self, size):
        return {
            "type": "icon", "size": size, "paths": self.report["icon"], "color": self.ink, "accent": self.accent,
            "stroke": self.stroke,
        }

    def range(self, size, **more):
        return [
            self.label(f"{name} {self.report[key]}°", size, **more) for name, key in (("최고", "high"), ("최저", "low"))
        ]

    def weather(self, credit="right", now=400):
        """Icon, temperature and range next to each other, or None."""
        if self.report is None:
            return None
        if isinstance(self.report, str):
            return column(self.label(self.report, 4.2, wrap=True), w=48)
        degrees = self.label(f"{self.report['now']}°", 9, color=self.ink, weight=now)
        parts = row(self.icon(11), degrees, column(*self.range(4.2)), gap=1.6, align="center")
        return column(parts, self.label(CREDIT, 2.8, align=credit), gap=0.6)

    def foot(self, center=True, weight=400, now=400):
        """The date and the weather along the bottom. Without weather, some themes show the date larger."""
        report = self.weather(now=now)
        if report is None and center:
            return self.date(7, weight=weight, align="center")
        return row(self.date(5, weight=weight), report, justify="between", align="center")


def basic(look):
    form = f"A {look.form}" if look.half else look.form
    report = look.weather(credit="center")
    return column(
        look.time(form, look.pick(26, 19, 16, 9), weight=600, line=1.1, align="center"),
        look.date(6, color="muted", align="center"),
        report and row(report, justify="center", pad=[0, 1.25]),
        justify="center",
    )


def standby(look):
    size = look.pick(33, 21, 27, 17.5)
    clock = row(
        look.time("A", 6, weight=700, line=1) if look.half else None,
        look.time(look.form, size, color=look.accent, weight=700, spacing=-0.03, line=1),
        gap=2, align="baseline", justify="center",
    )
    return column(
        column(clock, grow=1, justify="center"), look.foot(weight=600, now=700), bg="#000", pad=5,
    )


def material(look):
    big = {"weight": 800, "line": 0.92, "align": "center"}
    size = 25 if look.half else 29
    digits = column(
        look.time("A", 5.4, weight=800, line=1.3, align="center") if look.half else None,
        look.time(look.hour, size, **big), look.time("mm", size, color=look.accent, **big),
        justify="center", grow=1,
    )
    seconds = column(look.time("ss", 9, weight=800, line=0.92), pad=[3, 5], at=[1, 1]) if look.seconds else None
    clock = box(
        "stack", row(digits, row(w=10) if look.seconds else None), seconds, bg="#9eeffd", radius=6, grow=1
    )
    date = column(
        look.date(5.4, weight=700, line=1.3, wrap=True), bg="#cde7ec", radius=6, pad=[4, 0], justify="center", grow=2
    )
    if look.report is None:
        report = None
    elif isinstance(look.report, str):
        report = [look.label(look.report, 4.2, wrap=True)]
    else:
        now = look.label(f"{look.report['now']}°", 7.5, color=look.ink, weight=800)
        report = [
            row(look.icon(9.5), now, gap=1.6, align="center"),
            row(*look.range(3.5, line=1.44), gap=1.75),
            look.label(CREDIT, 2.4, wrap=True),
        ]
    panel = report and column(*report, bg="#dae2ff", radius=6, pad=[3.5, 0], justify="center", grow=3)
    return row(clock, column(date, panel, gap=2.5, w=36), bg="#f5fafb", pad=4, gap=2.5)


def fluent(look):
    clock = row(
        look.time("A", 6, line=1) if look.half else None,
        look.time(look.form, look.pick(28, 18.5, 23, 15), weight=300, spacing=-0.03, line=1),
        gap=2, align="baseline",
    )
    report = look.weather(credit="left")
    card = column(
        look.date(5, color=look.accent, weight=600), clock,
        report and column(row(h=0.2, bg="#d1d1d1"), row(report), gap=1.5),
        grow=1, bg="#fff", radius=2.4, shadow=True, pad=[6, 2], justify="evenly",
    )
    return column(card, bg=SKY, pad=5)


def dot(look):
    digits = {
        "type": "dots", "time": look.form, **look.zone, "glyphs": GLYPHS, "color": look.ink, "accent": look.accent,
        "accent_at": [2, 5, 6, 7],
    }
    clock = column(look.time("A", 5.4, line=1) if look.half else None, digits, gap=3, justify="center", grow=1)
    return column(clock, look.foot(center=False), bg="#000", pad=5)


def flip(look):
    size = 22 if look.seconds else 33
    white = {"color": "#f7f5ef", "weight": 700, "line": 1}
    noon = [column(look.time("A", 4.2, **white), pad=[2.5, 2], at=[0, 0])] if look.half else []
    cards = [
        flap(look.time(form, size, **white), 41, *(noon if form == look.hour else []), grow=1)
        for form in ([look.hour, "mm", "ss"] if look.seconds else [look.hour, "mm"])
    ]
    return column(
        column(row(*cards, gap=2.5), grow=1, justify="center"), look.foot(weight=700, now=700),
        bg="#f2b632", pad=[5, 4], gap=2.5,
    )


THEMES = {
    "basic": (basic, {"ink": "fg", "quiet": "muted", "accent": "fg"}),
    "standby": (standby, {"ink": "#fff", "quiet": "#a1a1a6", "accent": "#ff9f0a", "stroke": 2}),
    "material": (material, {
        "ink": "#051f23", "quiet": "#3f484a", "accent": "#006876", "stroke": 1.9, "font": "square",
    }),
    "fluent": (fluent, {"ink": "#242424", "quiet": "#616161", "accent": "#0f6cbd", "stroke": 1.3}),
    "dot": (dot, {"ink": "#fff", "quiet": "#a3a3a3", "accent": "#ff4538", "stroke": 1.5, "font": "tech"}),
    "flip": (flip, {"ink": "#1d1b16", "quiet": "#3d3414", "accent": "#1d1b16", "stroke": 1.9, "font": "tech"}),
}


def draw(settings, zone, report):
    theme, style = THEMES[settings["theme"]]
    return theme(Look(settings, zone, report if settings["weather"] else None, **style))


def main():
    start, stop = begin()
    common = start["settings"]
    clocks = [widget["settings"] for widget in start["widgets"]]
    screen = Screen()

    def show(report):
        screen.show([draw(settings, common["timeZone"], report) for settings in clocks])

    show(None)
    if not any(settings["weather"] for settings in clocks):
        stop.wait()
        return
    spot = weather.place(common)
    if spot is None:
        show("공통 설정에서 날씨 지역의 위도와 경도를 입력하세요")
        stop.wait()
        return
    loaded = wait = 0
    while not stop.wait(wait):
        try:
            show(weather.load(spot))
            loaded, wait = time.monotonic(), REFRESH
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            print(f"weather: {exc}", file=sys.stderr)
            wait = RETRY
            if time.monotonic() - loaded > STALE:
                show(None)


if __name__ == "__main__":
    main()
