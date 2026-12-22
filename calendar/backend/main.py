"""This month as a calendar, in the same themes as the clock."""

import calendar
from datetime import datetime
from zoneinfo import ZoneInfo

from nookboard_plugin import GLYPHS, SKY, Screen, begin, column, flap, row, text

WEEKDAYS = "월화수목금토일"  # In the order of Python's weekday().
SATURDAY, SUNDAY = 5, 6


class Look:
    """One calendar: the date it shows, and the colors and fonts of its theme."""

    def __init__(self, settings, today, ink, quiet, accent, on_accent, sun, sat, font="body", weight=400, round=3.6):
        self.today, self.first = today, SUNDAY if settings["weekStart"] == "sunday" else 0
        self.ink, self.quiet, self.accent, self.on_accent = ink, quiet, accent, on_accent
        self.weekend = {SATURDAY: sat, SUNDAY: sun}
        self.weight, self.round = weight, round
        self.title_font, self.grid_font = (
            font if settings[key] == "body" else settings[key] for key in ("titleFont", "gridFont")
        )

    def label(self, value, size, **more):
        return text(value, size, **{"color": self.ink, "font": self.title_font, "align": "center"} | more)

    def title(self, size, **more):
        return self.label(f"{self.today.year}년 {self.today.month}월", size, **{"line": 1.3} | more)

    def weekday(self, size, **more):
        return self.label(f"{WEEKDAYS[self.today.weekday()]}요일", size, **{"line": 1.3} | more)

    def cell(self, day, weekday, size):
        if not day:
            return row(grow=1)
        now = day == self.today.day
        number = text(
            str(day), 4.4, color=self.on_accent if now else self.weekend.get(weekday, self.ink), font=self.grid_font,
            weight=700 if now else self.weight, line=1, align="center",
        )
        if now:
            number = column(number, w=size, h=size, justify="center", bg=self.accent, radius=min(self.round, size / 2))
        return column(number, grow=1, justify="center", align="center")

    def grid(self, size=7.2, **more):
        order = [(self.first + i) % 7 for i in range(7)]
        names = [
            column(text(
                WEEKDAYS[weekday], 3.6, color=self.weekend.get(weekday, self.quiet), font=self.grid_font,
                weight=self.weight, line=1, align="center",
            ), grow=1)
            for weekday in order
        ]
        weeks = calendar.Calendar(self.first).monthdayscalendar(self.today.year, self.today.month)
        rows = [row(*(self.cell(d, w, size) for d, w in zip(week, order)), grow=1) for week in weeks]
        return column(row(*names), row(h=1.2), *rows, **{"grow": 1} | more)


def stacked(look, title, weekday, size=7.2, line=None):
    """The month above the grid, for themes that do not show today's date large."""
    head = row(look.title(5.4, weight=600, color=title), look.weekday(4.4, color=weekday),
               justify="between", align="baseline", pad=[2.5, 0])
    return [head, row(h=1.5), line, look.grid(size)]


def split(side, grid, gap=3, between=0, **more):
    """Today's date large on the left, the grid on the right."""
    return row(column(*side, w=33, justify="center", gap=between, **more), grid, pad=4, gap=gap)


def basic(look):
    return column(*stacked(look, look.ink, look.quiet), pad=4)


def standby(look):
    side = [
        look.title(4.4, color=look.quiet, weight=600),
        look.label(str(look.today.day), 26, color=look.accent, weight=700, line=1, spacing=-0.03),
        look.weekday(5.4, weight=600),
    ]
    return split(side, look.grid()) | {"bg": "#000"}


def material(look):
    side = [
        look.title(4.4, weight=700),
        look.label(str(look.today.day), 24, color="#006876", weight=800, line=1),
        look.weekday(5.4, weight=700),
    ]
    grid = look.grid(bg="#cde7ec", radius=6, pad=[2, 2.5])
    return split(side, grid, gap=2.5, bg="#9eeffd", radius=6) | {"bg": "#f5fafb"}


def fluent(look):
    line = column(row(h=0.2, bg="#d1d1d1"), row(h=1.2))
    card = column(
        *stacked(look, look.accent, look.ink, 6.6, line), grow=1, bg="#fff", radius=2.4, shadow=True, pad=[3, 1.5]
    )
    return column(card, bg=SKY, pad=4)


def dot(look):
    day = {"type": "dots", "value": f"{look.today.day:02}", "glyphs": GLYPHS, "color": look.ink, "w": 29}
    side = [look.title(4.4, color=look.quiet), day, look.weekday(5.4, color=look.accent)]
    return split(side, look.grid(), gap=3, align="start", between=4) | {"bg": "#000"}


def flip(look):
    day = flap(look.label(str(look.today.day), 24, color="#f7f5ef", weight=700, line=1), 35)
    side = [look.title(4.4, weight=700), day, look.weekday(5.4, weight=700)]
    return split(side, look.grid(), between=2.5) | {"bg": "#f2b632"}


THEMES = {
    "basic": (basic, {
        "ink": "fg", "quiet": "muted", "accent": "fg", "on_accent": "bg", "sun": "#ff8a80", "sat": "#8ab8ff",
    }),
    "standby": (standby, {
        "ink": "#fff", "quiet": "#a1a1a6", "accent": "#ff9f0a", "on_accent": "#000", "sun": "#ff6961", "sat": "#64a8ff",
        "weight": 600,
    }),
    "material": (material, {
        "ink": "#051f23", "quiet": "#3f484a", "accent": "#006876", "on_accent": "#fff", "sun": "#ba1a1a",
        "sat": "#2f4b9b", "font": "square", "weight": 700,
    }),
    "fluent": (fluent, {
        "ink": "#242424", "quiet": "#616161", "accent": "#0f6cbd", "on_accent": "#fff", "sun": "#c50f1f",
        "sat": "#0f6cbd",
    }),
    "dot": (dot, {
        "ink": "#fff", "quiet": "#a3a3a3", "accent": "#ff4538", "on_accent": "#000", "sun": "#ff7a70", "sat": "#a3a3a3",
        "font": "tech",
    }),
    "flip": (flip, {
        "ink": "#1d1b16", "quiet": "#3d3414", "accent": "#1d1b16", "on_accent": "#f7f5ef", "sun": "#8f1408",
        "sat": "#123f8c", "font": "tech", "weight": 700, "round": 1.4,
    }),
}


def draw(settings, today):
    theme, style = THEMES[settings["theme"]]
    return theme(Look(settings, today, **style))


def main():
    start, stop = begin()
    zone = start["settings"]["timeZone"]
    screen = Screen()
    wait = 0
    # Checked every minute rather than once at midnight: a Pi has no clock of its own,
    # so the date can jump when it gets the time from the network after starting.
    while not stop.wait(wait):
        now = datetime.now(ZoneInfo(zone) if zone else None)
        screen.show([draw(widget["settings"], now.date()) for widget in start["widgets"]])
        wait = 60.05 - now.second - now.microsecond / 1e6


if __name__ == "__main__":
    main()
