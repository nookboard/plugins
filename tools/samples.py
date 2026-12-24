"""Writes samples.json of every plugin: the pages that the admin page shows without running the plugin.

    ../core/.venv/bin/python tools/samples.py

Run it after the look of a widget or a theme has changed. tests/test_look.py finds files that are out of date.
"""

import json

import gallery

# For every widget, the example of the gallery that stands for it.
SHOWN = {
    "clock": {"digital": "clock"},
    "calendar": {"month": "calendar"},
    "pi-status": {"overview": "pi-status"},
    "weather": {"today": "weather-today", "week": "weather-week"},
    "andong-bus": {"stop": "andong-bus"},
    "home-assistant": {"sensor": "home-sensor.t", "list": "home-list"},
    "world-clock": {"cities": "world"},
}


def files():
    """The text of each file, by plugin."""
    drawn = {theme: gallery.samples(theme) for theme in gallery.THEMES}
    for plugin, widgets in SHOWN.items():
        views = {
            widget: {theme: views[name] for theme, views in drawn.items()} for widget, name in widgets.items()
        }
        found = {"now": gallery.NOW.isoformat(), "views": views}
        yield plugin, json.dumps(found, ensure_ascii=False, separators=(",", ":")) + "\n"


def main():
    for plugin, text in files():
        path = gallery.ROOT / plugin / "samples.json"
        path.write_text(text)
        print(f"{path}: {len(text.encode()) // 1000} KB")


if __name__ == "__main__":
    main()
