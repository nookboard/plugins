"""This month as a calendar, in the same themes as the clock."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import WEEKDAYS, month, set_fonts

SUNDAY = 6
# Written by tools/korean_holidays.py. A backend only sees its own folder, so the table has to be in it.
HOLIDAYS = json.loads(Path(__file__).with_name("holidays.json").read_text())


def grid(theme, today, first, left, step, top, bottom, size):
    """The days, with the middle of the first column at left."""
    holidays = HOLIDAYS.get(str(today.year), ())

    def cell(x, y, height, number):
        background, color = theme.day(x, y, step, height, number - today.day)
        off = f"{today.month}-{number}" in holidays or today.replace(day=number).weekday() == SUNDAY
        return background, theme.sunday if off and number != today.day else color

    return month(today, first, left, step, top, bottom, size, theme.ink, theme.quiet, theme.sunday, theme.saturday,
                 theme.on, min(900, 700 + theme.heavier), cell=cell)


def arrange(theme, now, first, tall):
    day, name, weekday = str(now.day).zfill(2), f"{now.month}월", f"{WEEKDAYS[now.weekday()]}요일"
    if tall:
        parts = [
            theme.number(day, 7, 6, 44, 26), theme.right(name, 10, 94, 7),
            theme.right(weekday, 10, 94, 20, theme.accent), grid(theme, now, first, 11, 13, 41, 109, 7.6),
        ]
    else:
        parts = [
            theme.number(day, 4, 7, 32, 21), theme.text(name, 6.6, 4, 35), theme.text(weekday, 6.6, 4, 44, theme.accent),
            grid(theme, now, first, 46, 8.2, 5, 65, 4.5),
        ]
    return theme.page(*parts, hour=now.hour, tall=tall)


def draw(settings, now, tall=False):
    theme = nookboard_themes.get(settings["theme"])
    chosen = {role: theme.font if settings[key] == "body" else settings[key]
              for role, key in (("text", "titleFont"), ("grid", "gridFont"))}
    return set_fonts(arrange(theme, now, SUNDAY if settings["weekStart"] == "sunday" else 0, tall), chosen)


def main():
    start, stop = begin()
    zone = start["settings"]["timeZone"]
    screen = Screen()
    wait = 0
    # Checked every minute rather than once at midnight: a Pi has no clock of its own,
    # so the date can jump when it gets the time from the network after starting.
    while not stop.wait(wait):
        now = datetime.now(ZoneInfo(zone) if zone else None)
        screen.show([draw(widget["settings"], now, widget.get("columns", 1) > 1) for widget in start["widgets"]])
        wait = 60.05 - now.second - now.microsecond / 1e6


if __name__ == "__main__":
    main()
