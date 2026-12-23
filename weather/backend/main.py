"""The weather of the next hours and days, in the themes of the clock."""

import json
import sys
import time
from datetime import datetime

import forecast
import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import center, credit, kind, name, set_fonts
from nookboard_themes.base import digits_wide
from nookboard_weather import place

REFRESH = 15 * 60
RETRY = 60
STALE = 2 * 60 * 60
WET = 30  # From this chance of rain or snow on, it is shown.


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


def today(theme, report, hour, tall):
    now = Now(report)
    value = f"{now.degrees}°"
    if tall:
        top, first, step, wide, high, size, name_size = 74, 11.5, 19.25, 18, 23, 7.8, 6.6
        parts = [
            theme.number(value, 7, 6, 48, 26), theme.weather(now.kind, 82, 20, 28), theme.text(now.state, 8, 7, 43, weight=700),
            theme.text(now.range, 7.4, 7, 56, theme.quiet, 500),
        ]
    else:
        top, first, step, wide, high, size, name_size = 46.4, 11, 19.5, 18, 15.8, 6.4, 4.6
        parts = [
            theme.number(value, 5, 4, 42, 25.2), theme.weather(now.kind, 78.5, 17.85, 33),
            theme.text(now.state, 5.4, 5, 32.5, weight=700), theme.text(now.range, 5, 5, 39, theme.quiet, 500),
        ]
    # Two digits below zero would touch the edges of a tile.
    size = min(size, 13.6 / max(digits_wide(f"{one['degrees']}°") for one in now.hours))
    for i, one in enumerate(now.hours):
        x, first_one = first + i * step, i == 0
        parts += [
            theme.tile(x - 0.5 - wide / 2, top, wide, high, first_one),
            theme.text(f"{one['degrees']}°", size, x, top + high * 0.1, theme.tile_color(first_one), place=center),
            theme.text(one["name"], name_size, x - 0.5, top + high * 0.6076, theme.tile_quiet(first_one), 500, center),
        ]
    return theme.page(*parts, credit(theme.quiet, tall=tall), hour=hour, weather=now.kind, tall=tall)


def week(theme, report, hour, tall):
    days = report["days"]
    low, high = min(day["low"] for day in days), max(day["high"] for day in days)
    if tall:
        size, above, name_top, picture_top, top, bottom, rain = 7.4, 10, 5, 25, 46, 78, 93
    elif theme.pictures:
        size, above, name_top, picture_top, top, bottom, rain = 5.6, 7.4, 3, 17, 33.5, 47, 56
    else:
        size, above, name_top, picture_top, top, bottom, rain = 5.8, 8.3, 3, None, 18.3, 44.7, 55.5
    parts = []
    for i, day in enumerate(days):
        x, first = 10 + i * 20, i == 0
        color = theme.accent if first else None
        parts += [
            theme.text(day["name"], size - 0.4, x, name_top, color, place=center),
            picture_top and theme.weather(kind(day["code"]), x, picture_top, 14),
            theme.text(f"{day['high']}°", size, x + 0.6, top - above, place=center),
            theme.span(*((high - day[key]) / max(1, high - low) for key in ("high", "low")), x, top, bottom - top, first),
            theme.text(f"{day['low']}°", size - 0.4, x + 0.6, bottom + 2.8, theme.quiet, 500, center),
            theme.text(f"{day['rain']}%", size * 0.83, x, rain, theme.wet or theme.ink, 700, center)
            if day["rain"] >= WET else None,
        ]
    return theme.page(*parts, credit(theme.quiet, tall=tall), hour=hour, weather=kind(report["code"], report["day"]), tall=tall)


def draw(widget, settings, report, hour=12, tall=False):
    theme = nookboard_themes.get(settings["theme"])
    view = (today if widget == "today" else week)(theme, report, hour, tall)
    return set_fonts(view, {"text": theme.font if settings["font"] == "body" else settings["font"]})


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
            hour = datetime.now().hour
            screen.show([
                draw(widget["widget"], widget["settings"], report, hour, widget.get("columns", 1) > 1)
                for widget in widgets
            ])
            loaded, wait = time.monotonic(), REFRESH
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            print(f"weather: {exc}", file=sys.stderr)
            wait = RETRY
            if loaded is None or time.monotonic() - loaded > STALE:
                fail("날씨를 불러오지 못했습니다")
                screen = Screen()  # Send everything again afterwards, because only that ends the error.


if __name__ == "__main__":
    main()
