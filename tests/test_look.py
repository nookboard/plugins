"""What can be measured about the looks: tools/gallery.py shows the rest."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))

import gallery  # noqa: E402
from nookboard.backends import MAX_LINE  # noqa: E402
from nookboard.notation import rgba  # noqa: E402

import nookboard_themes  # noqa: E402

THEMES = tuple(nookboard_themes.THEMES)
CREDIT = "Open-Meteo CC BY 4.0"


@pytest.fixture(scope="module", params=THEMES)
def drawings(request):
    """Every widget in this theme."""
    return request.param, gallery.samples(request.param)


def extent(mark):
    """About where a text without line breaks is, a little smaller than it can be."""
    x, y, w, _ = mark["at"]
    size = mark["size"]
    wide = size * sum(0.8 if char >= "가" else 0.25 if char in " :.()" else 0.52 for char in mark["text"])
    wide = min(wide, w) if w and w < 100 else wide
    x += (w - wide) * {"left": 0, "center": 0.5, "right": 1}[mark["align"]]
    return x, y + size * 0.2, x + wide, y + size * 0.8


def texts(view, tall):
    found = gallery.drawn(view, 400 / 3 if tall else 200 / 3)
    return [mark for mark in found if mark["kind"] == "text" and not mark["wrap"]]


def test_views_fit_in_a_message(drawings):
    for name, view in drawings[1].items():
        assert len(json.dumps({"type": "view", "widget": 0, "view": view})) < MAX_LINE, name


def test_texts_stay_on_the_page(drawings):
    for name, view in drawings[1].items():
        tall = name.endswith("-tall")
        for mark in texts(view, tall):
            left, top, right, bottom = extent(mark)
            low = 400 / 3 if tall else 200 / 3
            # The large numbers of a poster are cut off on purpose.
            assert left >= 0 and right <= 101 and bottom <= low and (top >= 0 or mark["size"] > 20), (name, mark["text"])


def test_texts_do_not_overlap(drawings):
    theme, views = drawings
    for name, view in views.items():
        if (theme, name) in (("poster", "clock"), ("poster", "clock-full")):
            continue  # Printing the minutes over the hours is the idea.
        places = [(mark["text"], *extent(mark)) for mark in texts(view, name.endswith("-tall"))]
        for i, (text, left, top, right, bottom) in enumerate(places):
            for other, *there in places[i + 1:]:
                apart = there[0] >= right or there[2] <= left or there[1] >= bottom or there[3] <= top
                assert apart, (name, text, other)


def test_texts_are_large_enough(drawings):
    """At least 15 pixels on a screen of 480 by 320, except for the source of the data."""
    for name, view in drawings[1].items():
        unit = 2.4 if name.endswith("-tall") else 4.8
        for mark in texts(view, name.endswith("-tall")):
            assert mark["text"] == CREDIT or mark["size"] * unit >= 14.3, (name, mark["text"], mark["size"] * unit)


def luminance(color):
    parts = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in rgba(color)[:3]]
    return sum(part * share for part, share in zip(parts, (0.2126, 0.7152, 0.0722)))


def contrast(one, other):
    light, dark = sorted((luminance(one), luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("name", THEMES)
def test_colors_can_be_told_apart(name):
    theme = nookboard_themes.get(name)
    grounds = set()
    for hour in range(24):
        for weather in ("sun", "rain"):
            bg = theme.page(hour=hour, weather=weather)["bg"]
            grounds |= {bg} if isinstance(bg, str) else {color for _, color in bg["stops"]}
    for ground in grounds:
        assert contrast(theme.ink, ground) >= 4.5 and contrast(theme.quiet, ground) >= 4.5, ground
        # The accent and the alarm are never the only sign, but still have to be seen.
        assert contrast(theme.accent, ground) >= 3 and contrast(theme.alarm, ground) >= 3, ground
    if name != "plain":  # Which has no filled shapes behind text.
        assert contrast(theme.on, theme.accent) >= 4.5
