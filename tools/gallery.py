"""Draws every widget in every theme on one page, and says what changed since an earlier run.

    ../core/.venv/bin/python tools/gallery.py /tmp/before
    ... change something ...
    ../core/.venv/bin/python tools/gallery.py /tmp/after --against /tmp/before

Open index.html in the folder. A browser draws the pages, so letters can differ a little from the Pi, which uses Pango.
"""

import argparse
import html
import importlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT.parent / "core"
sys.path[:0] = [str(CORE), str(CORE / "nookboard/sdk")]

from nookboard.fonts import FAMILIES  # noqa: E402
from nookboard.native.board import text_of  # noqa: E402
from nookboard.notation import path_steps, rgba  # noqa: E402
from nookboard.views import check_view  # noqa: E402
from nookboard_themes import THEMES  # noqa: E402

MODULES = ("main", "weather", "forecast", "arrivals", "hass", "entities", "cities")  # Every plugin has its own files with these names.
FILES = {
    "Pretendard Variable": {"PretendardVariable": "45 920"},
    "IBM Plex Sans KR": {"IBMPlexSansKR-Regular": 400, "IBMPlexSansKR-Medium": 500, "IBMPlexSansKR-Bold": 700},
}
MOVED = 0.02  # Numbers are rounded, so smaller differences do not count.

NOW = datetime(2026, 12, 22, 20, 48, 56)
GB = 2**30
STATE = {
    "temperature": 51.2, "cpu": 0.21, "memory": {"used": 2.4 * GB, "total": 3.7 * GB},
    "disk": {"used": 7.2 * GB, "total": 28.6 * GB}, "uptime": 13500, "undervoltage": False,
}
BAD = STATE | {"temperature": 83.0, "cpu": 0.97, "uptime": 200000, "undervoltage": True}
REPORT = {
    "now": 5, "code": 2, "day": True, "rain": 40,
    "hours": [{"name": name, "degrees": degrees} for name, degrees in
              (("지금", 5), ("18시", 4), ("21시", 2), ("0시", 0), ("3시", -2))],
    "days": [{"name": name, "high": high, "low": low, "rain": rain, "code": code} for name, high, low, rain, code in
             (("오늘", 6, -3, 0, 2), ("수", 3, -5, 60, 71), ("목", 5, -1, 40, 61), ("금", 8, 0, 0, 3), ("토", 7, -2, 10, 0))],
}
FROST = REPORT | {
    "now": -12, "code": 73, "day": False, "hours": [hour | {"degrees": -10 - i} for i, hour in enumerate(REPORT["hours"])],
    "days": [day | {"high": -10, "low": -21, "rain": 100, "code": 95} for day in REPORT["days"]],
}
BUSES = [
    {"routeName": "순환1-1", "via": "교보생명 -> 하회마을", "stationOrd": 5, "provideType": "곧 도착",
     "lastStopName": "교보생명", "rstop": "1구간전"},
    {"routeName": "급행2", "via": "봉정사 -> 안동시농산물도매시장앞", "stationOrd": 5, "provideType": "약 12분후 도착",
     "lastStopName": "안동시농산물도매시장건너", "rstop": "12구간전"},
    {"routeName": "110", "via": "교보생명 -> 하회마을", "stationOrd": 5, "provideType": "21시 25분 출발 예정"},
    {"routeName": "210", "via": "교보생명 -> 하회마을", "stationOrd": 1, "provideType": "다음날 7시 40분 출발 예정"},
]
HOME = {
    "sensor.t": ("23.46", {"friendly_name": "거실 온도", "unit_of_measurement": "°C"}),
    "sensor.cold": ("-12.5", {"friendly_name": "아주 긴 이름을 가진 베란다 냉동고 온습도 센서", "unit_of_measurement": "°C"}),
    "sensor.h": ("48.2", {"friendly_name": "거실 습도", "unit_of_measurement": "%"}),
    "sensor.w": ("12345.6", {"friendly_name": "전력", "unit_of_measurement": "W"}),
    "binary_sensor.d": ("on", {"friendly_name": "현관문", "device_class": "door"}),
    "sensor.kwh": ("1234567.8", {"friendly_name": "누적 발전량", "unit_of_measurement": "kWh"}),
    "sensor.text": ("오늘은 재활용 쓰레기를 버리는 날입니다", {"friendly_name": "알림"}),
    "sensor.gone": ("unavailable", {"friendly_name": "안방 공기청정기"}),
    "binary_sensor.s": ("on", {"friendly_name": "주방 연기", "device_class": "smoke"}),
}


def load(plugin, module="main"):
    for name in MODULES:
        sys.modules.pop(name, None)
    sys.path.insert(0, str(ROOT / plugin / "backend"))
    try:
        return importlib.import_module(module)
    finally:
        sys.path.pop(0)


def samples(theme):
    """Every widget with usual and with difficult content, by name. Those for half of a screen end in -tall."""
    views = {}
    clock, calendar, status = load("clock"), load("calendar"), load("pi-status")
    weather, bus = load("weather"), load("andong-bus")
    home, world = load("home-assistant"), load("world-clock")
    towns = {"theme": theme, "font": "body", "hour12": False, "city1": "newyork", "city2": "newdelhi", "city3": "seoul",
             "city4": "buenosaires"}
    states = {id: {"entity_id": id, "state": state, "attributes": more} for id, (state, more) in HOME.items()}
    readings = {id: home.hass.read(state, NOW.astimezone()) for id, state in states.items()}
    buses = bus.arrivals.read_buses(BUSES, set(), NOW)
    settings = {"theme": theme, "font": "body"}
    times = {"theme": theme, "timeFont": "body", "dateFont": "body", "hour12": False, "seconds": False, "weather": False}
    full = times | {"hour12": True, "seconds": True, "weather": True}
    days = {"theme": theme, "titleFont": "body", "gridFont": "body", "weekStart": "sunday"}
    for tall, end in ((False, ""), (True, "-tall")):
        views[f"clock{end}"] = clock.draw(times, "", None, NOW, tall)
        views[f"clock-full{end}"] = clock.draw(full, "", REPORT | {"now": -12}, NOW, tall)
        views[f"calendar{end}"] = calendar.draw(days, NOW, tall)
        views[f"pi-status{end}"] = status.draw(settings, STATE, NOW.hour, tall)
        views[f"pi-status-bad{end}"] = status.draw(settings, BAD, NOW.hour, tall)
        for widget in ("today", "week"):
            views[f"weather-{widget}{end}"] = weather.draw(widget, settings, REPORT, 14, tall)
            views[f"weather-{widget}-frost{end}"] = weather.draw(widget, settings, FROST, NOW.hour, tall)
        views[f"andong-bus{end}"] = bus.draw(settings, "안동역(안동터미널)", buses, NOW, tall)
        for id, reading in readings.items():
            views[f"home-{id}{end}"] = home.draw(settings, reading, NOW.hour, tall)
        views[f"home-list{end}"] = home.draw(settings, list(readings.values())[:4], NOW.hour, tall)
        views[f"home-list-long{end}"] = home.draw(settings, [readings[id] for id in ("sensor.kwh", "binary_sensor.d", "sensor.text", "sensor.gone")], NOW.hour, tall)
        views[f"home-list-danger{end}"] = home.draw(
            settings, [readings[id] for id in ("binary_sensor.s", "binary_sensor.d", "sensor.gone", "sensor.h")],
            NOW.hour, tall)
        # From Seoul, wherever this runs: the days and differences depend on it.
        here = NOW.replace(tzinfo=ZoneInfo("Asia/Seoul"))
        views[f"world{end}"] = world.draw(towns, here, tall)
        views[f"world-half{end}"] = world.draw(towns | {"hour12": True, "city3": "nowhere"}, here, tall)
        views[f"home-empty{end}"] = home.draw(settings, "위젯 설정에서 엔티티를 고르세요", NOW.hour, tall)
    return views


# Placing, as nookboard/native/painter.py does it for what the themes use

def pad(node):
    both = node["pad"]
    return both if isinstance(both, list | tuple) else (both, both)


def size(node, width=None):
    width = node.get("w", width)
    kind = node["type"]
    if kind == "text":
        w, h = width or 0, node["size"] * node["line"]
    elif kind == "icon":
        w = h = node["size"]
    elif kind == "dots":
        glyphs = [node["glyphs"][char].split()[0] for char in text_of(node, NOW)]
        w = width or 90
        h = w / (sum(map(len, glyphs)) + len(glyphs) - 1) * 7
    else:
        x, y = pad(node)
        sizes = [size(child, None if width is None else width - 2 * x) for child in node["children"]]
        w = max((one[0] for one in sizes), default=0) + 2 * x
        h = (sum if kind == "column" else max)([one[1] for one in sizes] or [0]) + 2 * y
    return node.get("w", w), node.get("h", h)


def marks(node, x, y, w, h):
    """Everything that is drawn, from back to front, each with its place on the page."""
    kind = node["type"]
    if kind == "row" and node["children"] or kind == "bar":
        raise NotImplementedError(f"the gallery cannot draw {kind!r} yet")
    if "bg" in node:
        yield {"kind": "box", "at": [x, y, w, h], "color": node["bg"], "radius": node["radius"]}
    if kind == "stack":
        for child in node["children"]:
            at = child.get("at") or (None, None)
            wide, high = size(child, w)
            wide, high = w if at[0] is None else wide, h if at[1] is None else high
            yield from marks(child, x + (w - wide) * (at[0] or 0), y + (h - high) * (at[1] or 0), wide, high)
    elif kind == "column":
        left, top = pad(node)
        for child in node["children"]:
            wide, high = size(child, w - 2 * left)
            yield from marks(child, x + left, y + top, wide, high)
            top += high
    elif kind == "icon":
        for path in node["paths"]:
            color = node["accent" if path["accent"] else "color"]
            yield {"kind": "path", "at": [x, y, w, h], "color": color, "d": path["d"],
                   "width": path.get("width", node["stroke"])}
    elif kind == "dots":
        yield {"kind": "dots", "at": [x, y, w, h], "color": node["color"], "off": node["off"],
               "glyphs": [node["glyphs"][char].split() for char in text_of(node, NOW)]}
    elif kind == "text":
        yield {"kind": "text", "at": [x, y, node.get("w", 0), h], "text": text_of(node, NOW)} | {
            key: node[key] for key in ("size", "color", "font", "weight", "spacing", "align", "line", "wrap")}


def drawn(view, height=200 / 3):
    return list(marks(check_view(json.loads(json.dumps(view))), 0, 0, 100, height))


# Drawing

def css(color):
    if isinstance(color, str):
        red, green, blue, alpha = rgba(color)
        return f"rgba({red * 255:.0f},{green * 255:.0f},{blue * 255:.0f},{alpha:.3f})"
    stops = ",".join(f"{css(one)} {share * 100:g}%" for share, one in color["stops"])
    return f"linear-gradient({color['angle']}deg,{stops})"


def tag(mark):
    x, y, w, h = mark["at"]
    place = f"left:{x:.3f}em;top:{y:.3f}em;width:{w:.3f}em;height:{h:.3f}em"
    if mark["kind"] == "box":
        return f'<i style="{place};background:{css(mark["color"])};border-radius:{min(mark["radius"], w / 2, h / 2):g}em"></i>'
    if mark["kind"] == "path":
        return (f'<svg viewBox="0 0 24 24" style="{place}"><path d="{mark["d"]}" stroke="{css(mark["color"])}" '
                f'stroke-width="{mark["width"]}"/></svg>')
    if mark["kind"] == "dots":
        circles, column = [], 0
        for glyph in mark["glyphs"]:
            circles += [
                f'<circle cx="{column + i + .5}" cy="{j + .5}" r=".42" fill="{css(mark["color" if bit == "1" else "off"])}"/>'
                for j, line in enumerate(glyph) for i, bit in enumerate(line)
            ]
            column += len(glyph[0]) + 1
        return f'<svg viewBox="0 0 {column - 1} 7" style="{place}">{"".join(circles)}</svg>'
    size = mark["size"]
    return (
        f'<b{" class=cut" if w and not mark["wrap"] else ""} style="left:{x / size:.3f}em;top:{y / size:.3f}em;width:{f"{w / size:.3f}em" if w else "auto"};'
        f'font:{mark["weight"]} {size}em/{mark["line"]} \'{FAMILIES[mark["font"]]}\';color:{css(mark["color"])};'
        f'letter-spacing:{mark["spacing"]}em;text-align:{mark["align"]};white-space:{"pre-wrap" if mark["wrap"] else "pre"}">'
        f'{html.escape(mark["text"])}</b>'
    )


def picture(found, name, tall):
    return f'<figure><div class="{"tall" if tall else "page"}">{"".join(map(tag, found))}</div><figcaption>{name}</figcaption></figure>'


def sheet(pictures):
    fonts = (CORE / "nookboard/static/fonts").as_uri()
    faces = "".join(
        f'@font-face{{font-family:"{family}";src:url("{fonts}/{file}.woff2");font-weight:{weight}}}'
        for family, files in FILES.items() for file, weight in files.items()
    )
    return f"""<!DOCTYPE html><meta charset="utf-8"><title>Nookboard</title><style>{faces}
body{{margin:8px;background:#777;font:12px sans-serif;display:flex;flex-wrap:wrap;gap:8px}} figure{{margin:0}}
.page,.tall{{position:relative;overflow:hidden;width:480px;height:320px;font-size:4.8px}}
.tall{{width:240px;font-size:2.4px}}
i,b,svg{{position:absolute;display:block}} b{{word-break:keep-all;font-feature-settings:"tnum"}} .cut{{overflow-x:clip;text-overflow:ellipsis}}
svg{{overflow:visible;fill:none;stroke-linecap:round;stroke-linejoin:round}}</style>{"".join(pictures)}"""


# Comparing

def same(one, other):
    if isinstance(one, float | int) and isinstance(other, float | int):
        return abs(one - other) <= MOVED
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(same, one, other))
    if isinstance(one, dict) and isinstance(other, dict):
        return one.keys() == other.keys() and all(same(one[key], other[key]) for key in one)
    return one == other


def split(found):
    """One mark for every shape: a path may hold many discs, in any order."""
    for mark in found:
        if mark["kind"] == "path":
            for part in mark["d"].split("M")[1:]:
                yield mark | {"d": [list(step) for step in path_steps(f"M{part}")]}
        else:
            yield mark


def difference(before, after):
    """What is only in one of two drawings."""
    left, extra = list(split(before)), []
    for mark in split(after):
        match = next((i for i, one in enumerate(left) if same(one, mark)), None)
        if match is None:
            extra.append(mark)
        else:
            del left[match]
    return left, extra


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="where to write the pages")
    parser.add_argument("--against", type=Path, help="the folder of an earlier run")
    parser.add_argument("--themes", nargs="+", choices=THEMES, default=list(THEMES), metavar="THEME")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)

    old = json.loads((args.against / "marks.json").read_text()) if args.against else {}
    new, changed = {}, []
    for theme in args.themes:
        shown = []
        for name, view in samples(theme).items():
            key, tall = f"{theme}/{name}", name.endswith("-tall")
            new[key] = json.loads(json.dumps(drawn(view, 400 / 3 if tall else 200 / 3)))
            shown.append(picture(new[key], key, tall))
            if key in old and any(sides := difference(old[key], new[key])):
                changed += [picture(old[key], f"{key} 이전", tall), picture(new[key], f"{key} 이후", tall)]
                print(f"{key}: {len(sides[0])} gone, {len(sides[1])} new")
        (args.folder / f"{theme}.html").write_text(sheet(shown))
    (args.folder / "marks.json").write_text(json.dumps(new, ensure_ascii=False))
    pages = [*args.themes, *(["changes"] if args.against else [])]
    if args.against:
        (args.folder / "changes.html").write_text(sheet(changed))
        print(f"{len(changed) // 2} of {len(new)} changed")
    links = "".join(f'<p><a href="{page}.html">{page}</a></p>' for page in pages)
    (args.folder / "index.html").write_text(f'<!DOCTYPE html><meta charset="utf-8"><title>Nookboard</title>{links}')
    print(args.folder / "index.html")


if __name__ == "__main__":
    main()
