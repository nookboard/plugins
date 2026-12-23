"""The time in up to four cities, in the themes of the clock."""

from datetime import datetime
from zoneinfo import ZoneInfo

import cities
import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import set_fonts

ROWS = 4
MORNING, EVENING = 6, 18  # When the picture changes between the sun and the moon.


def ahead(minutes):
    """How far a city is ahead of this device."""
    if not minutes:
        return "같은 시각"
    hours, rest = divmod(abs(minutes), 60)
    parts = [f"{hours}시간" if hours else "", f"{rest}분" if rest else ""]
    return ("+" if minutes > 0 else "-") + " ".join(filter(None, parts))


class Look:
    """What a row shows, apart from the time, which the core keeps up to date."""

    def __init__(self, city, now):
        there = now.astimezone(ZoneInfo(city.zone))
        days = (there.date() - now.date()).days
        minutes = round((there.utcoffset() - now.utcoffset()).total_seconds() / 60)
        self.name, self.zone = city.name, city.zone
        self.note = " ".join(filter(None, ({-1: "어제", 1: "내일"}.get(days), ahead(minutes))))
        self.kind = "sun" if MORNING <= there.hour < EVENING else "moon"


def line(theme, look, form, y):
    route, ink, quiet = theme.row_colors(False)
    size = 9 if form == "HH:mm" else 7
    name = max(4.5, min(5.8, 33.5 / (0.94 * len(look.name))))  # The longest Korean names just fit.
    return [
        theme.row(3.5, y, 93, 13.6, False, (55,)),
        theme.weather(look.kind, 11.5, y + 6.8, 9),
        theme.text(look.name, name, 19, y + 4.6 - name / 2, ink, 600, w=35.5),
        theme.text(look.note, 4, 19, y + 8.4, quiet, 500, w=35.5),
        theme.right(form, size, 93.5, y + 6.8 - size / 2, route, 700, clock=True, zone=look.zone),
    ]


def tall_line(theme, look, form, y):
    """In two rows: the city, and below it the time."""
    route, ink, quiet = theme.row_colors(False)
    size = 10.5 if form == "HH:mm" else 8
    return [
        theme.row(4, y, 92, 24.4, False),
        theme.text(look.name, 7.4, 8, y + 3, ink, 600, w=70), theme.weather(look.kind, 86, y + 6.8, 10),
        theme.text(look.note, 6, 8, y + 15.2, quiet, 500, w=46),
        theme.right(form, size, 92, y + 17.8 - size / 2, route, 700, clock=True, zone=look.zone),
    ]


def missing(theme, name, y, tall):
    x, high, size = (8, 24.4, 6.8) if tall else (6.5, 13.6, 5)
    return [
        theme.row(4 if tall else 3.5, y, 92 if tall else 93, high, False),
        theme.text(f"{name}: 찾을 수 없는 도시", size, x, y + (high - size) / 2, theme.row_colors(False)[2], w=84),
    ]


def draw(settings, now, tall=False):
    """now has a time zone, that of the device."""
    theme = nookboard_themes.get(settings["theme"])
    chosen = [text for i in range(1, ROWS + 1) if (text := settings[f"city{i}"].strip())]
    form = "A h:mm" if settings["hour12"] else "HH:mm"
    one, x, width, step = (tall_line, 4, 92, 26.6) if tall else (line, 3.5, 93, 15)
    parts = [theme.rules(x, 3.3, width, step, ROWS)]
    for i, text in enumerate(chosen):
        city, y = cities.find(text), 4 + i * step
        parts.append(one(theme, Look(city, now), form, y) if city else missing(theme, text, y, tall))
    if not chosen:
        parts = [theme.text("위젯 설정에서 도시를 고르세요", 8 if tall else 5.6, 5, 40 if tall else 28, w=90,
                            align="center", wrap=True, line=1.2)]
    return set_fonts(theme.page(parts, hour=now.hour, tall=tall),
                     {"text": theme.font if settings["font"] == "body" else settings["font"]})


def main():
    start, stop = begin()
    screen, wait = Screen(), 0
    # Days, differences and pictures change on a full minute at the earliest.
    while not stop.wait(wait):
        now = datetime.now().astimezone()
        screen.show([draw(widget["settings"], now, widget.get("columns", 1) > 1) for widget in start["widgets"]])
        wait = 60.05 - now.second - now.microsecond / 1e6


if __name__ == "__main__":
    main()
