"""States from Home Assistant, in the themes of the clock."""

import copy
import json
import sys
import time
from dataclasses import replace
from datetime import datetime

import hass
import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import SIGNS, disc, ring, set_fonts, shapes, stroke

ROWS = 4
REFRESH = 10
RETRY = 15
DENIED = 5 * 60  # Home Assistant can ban an address after some wrong logins.
STALE = 60  # A single missed answer is not worth a message.


def wide(value):
    """About how many times its size a text is wide. Korean letters are square."""
    return sum(0.94 if char >= "가" or char in "MW" else 0.32 if char in " :-.,()" else 0.68 for char in value)


def shrink(value, width, largest):
    return min(largest, width / max(wide(value), 1))


def urgent(theme):
    """The same theme, with the color of its alarm where it would use its accent."""
    other = copy.copy(theme)
    other.accent = theme.alarm
    if theme.on == theme.accent:  # Its rows are not filled, so the text itself has the color.
        other.on = theme.alarm
    return other


def warning(x, y, size, color):
    """An exclamation mark in a ring, with its middle here. In some themes the alarm has the color of the accent."""
    thick = size * 0.11
    return shapes(color, ring(x, y, size * 0.5, thick), stroke([(x, y - size * 0.23), (x, y + size * 0.04)], thick),
                  disc(x, y + size * 0.23, size * 0.065))


def sensor(theme, reading, tall):
    """One value, as large as fits, with its name above and its unit below."""
    if tall:
        width, title, top, high, below, size = 86, 8.4, 28, 34, 74, 9
    else:
        width, title, top, high, below, size = 90, 6.6, 19, 27, 53, 7.2
    degrees = reading.unit == "°"
    if degrees or not reading.number or not reading.unit:  # Nothing is below, so the value gets that place too.
        high += 12
    left = title * 1.5 if reading.danger else 0
    parts = [
        theme.text(reading.name, max(shrink(reading.name, width - left, title), title * 0.72), 5 + left, 5, theme.quiet,
                   w=width - left),
        reading.danger and warning(5 + title / 2, 5 + title / 2, title, theme.alarm),
    ]
    if reading.missing:
        parts.append(theme.text(reading.value, 12, 5, top + (high - 12) / 2, theme.quiet, 500, w=width))
        return parts
    color = theme.alarm if reading.danger else None
    if not reading.number:
        largest = shrink(reading.value, width, 24)
        # A long text is easier to read in several lines than in tiny letters.
        if largest >= 10:
            parts.append(theme.text(reading.value, largest, 5, top + (high - largest) / 2, color, 700))
        else:
            parts.append(theme.text(reading.value, 10, 5, top, color, 700, w=width, wrap=True, line=1.2))
        return parts
    # The dots of core 0.10 have no comma.
    value = reading.value if "," in SIGNS else reading.value.replace(",", "")
    # Dots have the sign for degrees outside of their place.
    parts.append(theme.number(value + "°" * degrees, 5, top, width - 8 * degrees, high))
    if reading.unit and not degrees:
        parts.append(theme.text(reading.unit, size, 5, below, theme.quiet, w=width))
    if reading.unit == "%":
        parts[-1] = theme.text("%", size, 5, below, theme.quiet)
        parts.append(theme.meter(min(1, max(0, float(reading.value.replace(",", "")) / 100)), 16, below, width - 11))
    return parts


def line(theme, reading, y):
    theme = urgent(theme) if reading.danger else theme
    route, ink, quiet = theme.row_colors(reading.on)
    size = max(shrink(reading.text, 38, 5.6 if reading.missing else 7), 4)
    middle, left = y + 6.8, 8 if reading.danger else 0
    named = max(shrink(reading.name, 46 - left, 5.6), 4.4)
    return [
        theme.row(3.5, y, 93, 13.6, reading.on, (54,)),
        reading.danger and warning(9.3, middle, 5.6, ink),
        theme.text(reading.name, named, 6.5 + left, middle - named / 2, ink, 500, w=46 - left),
        theme.text(reading.text, size, 55.5, middle - size / 2, *((quiet, 500) if reading.missing else (route, 700)),
                   w=38, align="right"),
    ]


def tall_line(theme, reading, y):
    """In two rows: the name, and below it the value."""
    theme = urgent(theme) if reading.danger else theme
    route, ink, quiet = theme.row_colors(reading.on)
    size = max(shrink(reading.text, 84, 7.4 if reading.missing else 9.6), 6.2)
    left = 10 if reading.danger else 0
    return [
        theme.row(4, y, 92, 24.4, reading.on),
        reading.danger and warning(11.4, y + 6.6, 6.8, ink),
        theme.text(reading.name, 6.8, 8 + left, y + 3, ink, 500, w=84 - left),
        theme.text(reading.text, size, 8, y + 17 - size / 2, *((quiet, 500) if reading.missing else (route, 700)),
                   w=84, align="right"),
    ]


def note(theme, text, tall):
    size = 8 if tall else 5.6
    return theme.text(text, size, 5, 40 if tall else 28, w=90, align="center", wrap=True, line=1.2)


def draw(settings, content, hour=12, tall=False):
    """The content is one reading, a list of them, or a text that says why there is none."""
    theme = nookboard_themes.get(settings["theme"])
    if isinstance(content, str):
        parts = note(theme, content, tall)
    elif isinstance(content, list):
        one, x, width, top, step = (tall_line, 4, 92, 4, 26.6) if tall else (line, 3.5, 93, 4, 15)
        parts = [theme.rules(x, top - 0.7, width, step, ROWS)]
        parts += [one(theme, reading, top + i * step) for i, reading in enumerate(content[:ROWS])]
    else:
        parts = sensor(theme, content, tall)
    return set_fonts(theme.page(parts, hour=hour, tall=tall),
                     {"text": theme.font if settings["font"] == "body" else settings["font"]})


def chosen(widget):
    """The entities of a widget, each with the name it should have or an empty one."""
    settings = widget["settings"]
    ends = [""] if widget["widget"] == "sensor" else range(1, ROWS + 1)
    pairs = [(settings[f"entity{end}"].strip(), settings[f"name{end}"].strip()) for end in ends]
    return [(entity, own) for entity, own in pairs if entity]


def show(widget, states, now):
    """The view of one widget."""
    readings = []
    for entity, own in chosen(widget):
        state = states[entity]
        found = hass.read(state, now) if state else hass.Reading(entity, "찾을 수 없음", missing=True)
        readings.append(replace(found, name=own) if own else found)
    content = "위젯 설정에서 엔티티를 고르세요"
    if readings:
        content = readings[0] if widget["widget"] == "sensor" else readings
    return draw(widget["settings"], content, now.hour, widget.get("columns", 1) > 1)


def fail(message):
    print(json.dumps({"type": "error", "message": message}), flush=True)


def main():
    start, stop = begin()
    widgets = start["widgets"]
    wanted = {entity for widget in widgets for entity, _ in chosen(widget)}
    screen, loaded, wait = Screen(), None, 0
    while not stop.wait(wait):
        try:
            client = hass.Client(start["settings"], start["secrets"])
            states = {entity: client.state(entity) for entity in wanted}
            now = datetime.now().astimezone()
            screen.show([show(widget, states, now) for widget in widgets])
            loaded, wait = time.monotonic(), REFRESH
        except hass.Problem as exc:
            denied = isinstance(exc, hass.Denied)
            wait = DENIED if denied else RETRY
            if denied or loaded is None or time.monotonic() - loaded > STALE:
                fail(str(exc))
                screen = Screen()  # Send everything again afterwards, because only that ends the error.
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            print(f"home-assistant: {exc!r}", file=sys.stderr)
            wait = RETRY
            fail("Home Assistant의 응답을 읽을 수 없습니다")
            screen = Screen()


if __name__ == "__main__":
    main()
