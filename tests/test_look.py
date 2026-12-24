"""What can be measured about the looks: tools/gallery.py shows the rest."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))

import gallery  # noqa: E402
import samples  # noqa: E402
from nookboard.backends import MAX_LINE  # noqa: E402
from nookboard.notation import rgba  # noqa: E402
from nookboard.samples import find_sample  # noqa: E402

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


# What makes a view easy to read from across the room

def color_of(view, tall, text):
    return next(mark["color"] for mark in texts(view, tall) if mark["text"] == text)


def test_a_number_is_much_larger_than_its_name(drawings):
    """On a flower or on flaps too, where there is less room for it."""
    theme, views = drawings
    if theme in ("airport", "pixel"):
        return  # Every digit is a text of its own, or made of dots.
    for tall in ("", "-tall"):
        for id, value in (("sensor.t", "23.5°"), ("sensor.cold", "-12.5°"), ("sensor.w", "12,346"),
                          ("sensor.kwh", "1,234,568")):
            sizes = {mark["text"]: mark["size"] for mark in texts(views[f"home-{id}{tall}"], bool(tall))}
            name = next(iter(sizes.values()))
            assert sizes[value] >= 1.75 * name, (id + tall, sizes)


@pytest.mark.parametrize("name", ("plain", "window"))
def test_no_scale_looks_like_a_slider(name):
    """A knob would invite a touch. A tip in the accent is fine if it is small, and never thicker than the bar."""
    theme = nookboard_themes.get(name)
    for scale in (theme.meter(0.5, 5, 5, 60), theme.span(0.2, 0.8, 50, 5, 40, True), theme.span(0.2, 0.8, 50, 5, 40)):
        behind = gallery.drawn(theme.page())
        paths = [mark for mark in gallery.drawn(theme.page(scale)) if mark["kind"] == "path" and mark not in behind]
        track, bar, *tips = [mark["width"] / 24 * mark["at"][2] for mark in paths]
        assert track <= bar and all(tip <= bar and tip < 2 for tip in tips), (track, bar, tips)


def test_every_theme_puts_a_text_at_the_same_height():
    for tall in (False, True):
        heights = set()
        for name in THEMES:
            theme = nookboard_themes.get(name)
            view = theme.page(theme.text("a", 8, 5, 50, font="body"), tall=tall)
            [mark] = [mark for mark in gallery.drawn(view, 400 / 3) if mark["kind"] == "text"]
            heights.add(round(mark["at"][1], 1))
        assert len(heights) == 1, heights


def test_airport_is_yellow_only_for_what_matters_now():
    theme = nookboard_themes.get("airport")
    assert theme.accent not in theme.row_colors(False)
    assert theme.row_colors(True)[0] == theme.accent
    marks = gallery.drawn(theme.page(theme.number("-12.5°", 5, 5, 90, 30, font="body")))
    assert {mark["color"] for mark in marks if mark["kind"] == "text"} == {theme.ink}


def test_pixel_is_red_only_for_a_problem():
    theme = nookboard_themes.get("pixel")
    for color in (theme.ink, theme.alarm):
        [mark] = [mark for mark in gallery.drawn(theme.page(theme.number("51°", 5, 5, 40, 26, color)))
                  if mark["kind"] == "path"]
        assert mark["color"] == color


def test_holidays_have_the_color_of_sundays(drawings):
    theme, views = drawings
    sunday = nookboard_themes.get(theme).sunday
    for name in ("calendar", "calendar-tall"):
        tall = name.endswith("-tall")
        assert color_of(views[name], tall, "25") == color_of(views[name], tall, "20") == sunday
        assert color_of(views[name], tall, "24") != sunday


def test_the_stop_a_bus_is_at_can_be_read(drawings):
    """It is what people look for, so it gets the room before where the bus ends."""
    for name in ("andong-bus", "andong-bus-tall"):
        for mark in texts(drawings[1][name], name.endswith("-tall")):
            if mark["text"] in ("교보생명", "안동시농산물도매시장건너"):
                assert mark["size"] * 0.94 * len(mark["text"]) <= mark["at"][2] + 0.1, (name, mark)


@pytest.mark.parametrize(("plugin", "text"), list(samples.files()), ids=list(samples.SHOWN))
def test_samples_are_up_to_date(plugin, text):
    assert (gallery.ROOT / plugin / "samples.json").read_text() == text, "run tools/samples.py"


@pytest.mark.parametrize("plugin", samples.SHOWN)
def test_every_widget_has_a_sample_in_every_theme(plugin):
    manifest = json.loads((gallery.ROOT / plugin / "manifest.json").read_text())
    data = (gallery.ROOT / plugin / "samples.json").read_bytes()
    for widget in manifest["widgets"]:
        for theme in THEMES:
            assert find_sample(data, widget["id"], theme), (widget["id"], theme)
