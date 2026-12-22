"""This month as a calendar, in the same themes as the clock."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from nookboard_plugin import Screen, begin
from nookboard_scene import (
    BOARD, CREAM, DIM, FLAP, RED, UNLIT, WEEKDAYS, YELLOW, center, cookie, disc, dot_number, flap, flower, hills, month,
    page, panel, ribbons, right, set_fonts, shapes, sky, words,
)

SUNDAY = 6


class Look:
    def __init__(self, today, first):
        self.today, self.first = today, first
        self.day, self.month = str(today.day), f"{today.month}월"
        self.weekday = f"{WEEKDAYS[today.weekday()]}요일"


def round_mark(color, radius):
    return lambda x, y: shapes(color, disc(x, y, radius))


def plain(look):
    ink, quiet, accent = "#f2f4f5", "#a3adb5", "#ffb454"
    return page(
        "#101418", words(look.month, 9, 5.5, 4, ink), right(f"{look.day}일 {look.weekday}", 5.8, 95, 6.6, accent),
        month(look.today, look.first, 10, 13.3, 17.5, 65, 5.2, ink, quiet, "#ff9a8f", "#9cc2ff", "#101418", 500,
              round_mark(accent, 3.7)),
    )


def poster(look):
    dark, red, pale = "#1a1a1a", "#ff4a2e", "#ff8b77"
    parts = [
        words(look.day, 58, 0, -9.5, red, 900, spacing=-0.07), right(look.month, 7.4, 96, 5, dark, 800),
        right(look.weekday, 7.4, 96, 14, dark, 800), panel(-50, 45, 200, 21.7, dark),
    ]
    start = look.today - timedelta(days=(look.today.weekday() - look.first) % 7)
    for i in range(7):
        x, day = 9 + i * 13.7, start + timedelta(days=i)
        now, sunday = day == look.today, day.weekday() == SUNDAY
        if now:
            parts.append(panel(x - 6, 47, 12, 17.7, red, 3))
        parts += [
            center(WEEKDAYS[day.weekday()], 4.8, x, 49, dark if now else pale if sunday else "#c4c4c4", 700, "grid"),
            center(str(day.day), 7.2, x, 55.6, dark if now else pale if sunday else "#fff", 800, "grid"),
        ]
    return page("#f3efe9", parts, anchor=1)


def petal(look):
    red, pale = "#c2342b", "#ffe3d8"
    return page(
        pale, shapes(red, *flower(21.5, 33.3, 22)), center(look.month, 5.4, 21.5, 16.5, pale, 700),
        center(look.day, 19, 21.5, 23, weight=800, spacing=-0.05), center(look.weekday, 5.4, 21.5, 44, pale, 700),
        month(look.today, look.first, 50, 7.5, 5.5, 65, 4.8, "#3b0b08", "#8c4a40", red, "#2c4f9e", "#fff", 700,
              lambda x, y: shapes(red, *cookie(x, y, 4.3, 8))),
    )


def wave(look):
    ink, blue = "#0b2545", "#0f5fc2"
    return page(
        {"stops": [[0, "#eaf3ff"], [1, "#c4dcfb"]], "angle": 135}, ribbons(20, 86, 0.72),
        words(look.month, 9, 6, 7, ink, 700), words(look.day, 26, 5, 19, blue, 700, spacing=-0.05),
        words(look.weekday, 6.4, 6, 46, ink, 700), panel(41, 4, 55, 58.7, "#ffffffe6", 2),
        month(look.today, look.first, 46.5, 7.35, 8, 62, 4.8, ink, "#33517a", "#c42b1c", blue, "#fff", 600,
              round_mark(blue, 3.6)),
    )


def pixel(look):
    """The days to come are lit."""
    def cell(x, y, _, number):
        today = look.today.day
        color = RED if number == today else UNLIT if number < today else "#fff"
        return shapes(color, disc(x, y, 3.7)), "#c2c2c2" if number < today else "#000"

    return page(
        "#000", dot_number(look.day.zfill(2), 32, 4, 7), words(look.month, 6.6, 4, 35),
        words(look.weekday, 6.6, 4, 44, RED),
        month(look.today, look.first, 46, 8.2, 5, 65, 4.5, "#fff", DIM, RED, DIM, "#000", 700, cell=cell),
    )


def airport(look):
    def cell(x, y, height, number):
        high = min(9.3, height - 0.8)
        return panel(x - 3.6, y - high / 2, 7.2, high, YELLOW if number == look.today.day else FLAP, 1), None

    return page(
        BOARD, flap(look.month, 7, 4, 4, 34, 12.5, YELLOW), flap(look.day, 28, 4, 18, 34, 31),
        flap(look.weekday, 7, 4, 50.5, 34, 12.2),
        month(look.today, look.first, 46.4, 8, 6, 66, 4.8, CREAM, "#c9c2b0", "#ff8f7a", "#b9d4ff", "#1a1815", 700,
              cell=cell),
    )


def window(look):
    paper, wine = "#ffe3b0", "#8c2f55"
    colors, ground = sky("evening")
    return page(
        colors, shapes("#ffffff1c", disc(21, 31, 19)), shapes(paper, disc(21, 31, 15.5)),
        center(look.day, 20, 21, 21, wine, 700, spacing=-0.05), hills(*ground, 59),
        center(f"{look.month} {look.weekday}", 5.6, 21, 57.6, weight=700),
        month(look.today, look.first, 47.5, 7.7, 5.5, 64.5, 4.8, "#fff", "#f3cfd6", "#ffc07a", "#cfd8ff", wine, 600,
              round_mark(paper, 3.7)),
        anchor=1,
    )


THEMES = {  # And the font each one uses unless another is chosen.
    "plain": (plain, "body"), "poster": (poster, "body"), "petal": (petal, "body"), "wave": (wave, "body"),
    "pixel": (pixel, "tech"), "airport": (airport, "tech"), "window": (window, "body"),
}


def draw(settings, today):
    theme, font = THEMES[settings["theme"]]
    chosen = {role: font if settings[key] == "body" else settings[key]
              for role, key in (("text", "titleFont"), ("grid", "gridFont"))}
    return set_fonts(theme(Look(today, SUNDAY if settings["weekStart"] == "sunday" else 0)), chosen)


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
