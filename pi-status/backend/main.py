"""Reports how the Pi is doing. Reads only files, so it needs no network."""

import shutil
from pathlib import Path

from nookboard_plugin import Screen, begin
from nookboard_scene import (
    BOARD, CREAM, DIM, RED, UNLIT, YELLOW, center, cookie, disc, discs, dot_number, fit, flap, hills, page, panel, ribbons,
    right, ring, set_fonts, shapes, sky, stroke, words,
)

INTERVAL = 5
FIRST_INTERVAL = 0.5  # CPU use is measured between two readings, so the first one takes this long.

HOT = 80  # A Pi slows itself down from here.
FULL = 0.9


def temperature():
    try:
        return int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
    except (OSError, ValueError):
        return None


def undervoltage():
    """Whether the power supply is too weak, or None on a board that cannot tell."""
    for name in Path("/sys/class/hwmon").glob("*/name"):
        try:
            if name.read_text().strip() == "rpi_volt":
                return name.with_name("in0_lcrit_alarm").read_text().strip() == "1"
        except OSError:
            continue
    return None


def cpu_times():
    """Busy and total time since the start, over all cores."""
    with open("/proc/stat") as file:
        user, nice, system, idle, iowait, irq, softirq, steal = map(int, file.readline().split()[1:9])
    busy = user + nice + system + irq + softirq + steal
    return busy, busy + idle + iowait


def memory():
    with open("/proc/meminfo") as file:
        kilobytes = {line.split(":")[0]: int(line.split()[1]) for line in file}
    total = kilobytes["MemTotal"]
    return {"used": (total - kilobytes["MemAvailable"]) * 1024, "total": total * 1024}


def disk():
    # The sandbox has its own "/", but /usr is on the SD card. "free" leaves out what is reserved for root.
    usage = shutil.disk_usage("/usr")
    return {"used": usage.used, "total": usage.used + usage.free}


def uptime():
    with open("/proc/uptime") as file:
        return int(float(file.read().split()[0]))


def duration(seconds):
    minutes = seconds // 60
    hours, days = minutes // 60, minutes // 60 // 24
    if days:
        return f"{days}일 {hours % 24}시간"
    return f"{hours}시간 {minutes % 60}분" if hours else f"{minutes}분"


class Look:
    """What the widget shows."""

    def __init__(self, state):
        temperature = state["temperature"]
        self.hot = temperature is not None and temperature >= HOT
        self.degrees = "–" if temperature is None else str(round(temperature))
        self.warmth = self.degrees + ("" if temperature is None else "°")
        self.title = "온도 높음" if self.hot else "온도" if temperature is None else "온도 정상"
        self.weak = bool(state["undervoltage"])
        self.note = "전원 전압이 부족합니다" if self.weak else f"켜진 지 {duration(state['uptime'])}"
        shares = {
            "CPU": state["cpu"], "메모리": state["memory"]["used"] / state["memory"]["total"],
            "저장 공간": state["disk"]["used"] / state["disk"]["total"],
        }
        # Name, share, text, and whether it is nearly full.
        self.meters = [
            (name, min(1, max(0, share)), f"{round(share * 100)}%", share >= FULL) for name, share in shares.items()
        ]

    def said(self, size, x, y, w, color, alarm, align="left"):
        """How long it has been running, or a warning, on up to two lines."""
        return words(self.note, size, x, y, alarm if self.weak else color, 700 if self.weak else 600,
                     w=w, align=align, wrap=True, line=1.2)


def plain(look):
    ink, quiet, accent, alarm = "#f2f4f5", "#a3adb5", "#ffb454", "#ff8a80"
    numbers = [(look.title, None, look.warmth, look.hot), *look.meters]
    parts = []
    for i, (name, _, value, high) in enumerate(numbers):
        x, y = 6 + i % 2 * 48, 1.5 + i // 2 * 27.5
        color = alarm if high else ink if i else accent
        parts += [words(value, 17 if len(value) > 3 else 19, x, y, color, 500, spacing=-0.05),
                  words(name, 5, x + 0.6, y + 19.5, quiet, 500)]
    return page("#101418", parts, look.said(4.8, 6.6, 57.5, 90, quiet, alarm))


def poster(look):
    dark = "#10291b"
    color, pale = ("#ff5a36", "#ffd9cf") if look.hot else ("#8fe36b", "#c4e8b0")
    parts = [
        words(look.degrees, 56, 2, -8.5, dark, 900, spacing=-0.07) if len(look.degrees) < 3 else
        words(look.degrees, 34, 2, 4, dark, 900, spacing=-0.07),
        None if look.degrees == "–" else shapes(dark, ring(76, 8.6, 3.4, 2.6)),
        right(look.title, 5.4, 96, 20, dark, 800), look.said(4.8, 66, 27.5, 30, dark, dark, "right"),
    ]
    for i, (name, _, value, high) in enumerate(look.meters):
        x = 4 + i * 31.4
        parts += [panel(x, 45, 29.2, 18, dark, 4), words(name, 4.8, x + 3, 47.8, pale, 700),
                  words(value, 8.4, x + 3, 53.6, "#ff9d82" if high else "#fff", 800)]
    return page(color, parts)


def petal(look):
    shape, dark = ("#ff8f7a", "#4a0f0c") if look.hot else ("#7be0b0", "#06352a")
    parts = [
        shapes(shape, *cookie(27, 33.3, 25, 7, 0.34)), center(look.warmth, fit(look.warmth, 36, 18), 28.4, 15.5, dark, 800, spacing=-0.05),
        center(look.title, 5.2, 27, 35, dark, 700), look.said(4.4, 11, 42, 32, dark, "#8f1408", "center"),
    ]
    for i, ((name, share, value, high), color) in enumerate(zip(look.meters, ("#ff9d5c", "#ffd45c", "#7be0b0"))):
        y = 13 + i * 20.3
        parts += [
            shapes("#ffffff1f", ring(65, y, 7, 3.6)), shapes("#ff6f61" if high else color, ring(65, y, 7, 3.6, share)),
            words(name, 4.8, 76.5, y - 6.6, "#a9d8c6"), words(value, 7.8, 76.3, y - 0.8, "#ffa79c" if high else "#fff", 800),
        ]
    return page("#06352a", parts)


def bars(look, x, width, top, step, name, value, track, fill, alarm, alarm_text, thick=2.8):
    """The meters below each other. "name" and "value" are the colors of the texts."""
    parts = []
    for i, (label, share, text, high) in enumerate(look.meters):
        y, start = top + i * step, x + thick / 2
        end = start + width - thick
        parts += [
            words(label, 5.2, x, y + 0.8, name), right(text, 6.4, x + width, y, alarm_text if high else value, 700),
            shapes(track, stroke([(start, y + 10.4), (end, y + 10.4)], thick)),
            shapes(alarm if high else fill, stroke([(start, y + 10.4), (start + (end - start) * share, y + 10.4)], thick)),
        ]
    return parts


def wave(look):
    ink, quiet, alarm = "#0b2545", "#33517a", "#c42b1c"
    return page(
        {"stops": [[0, "#eaf3ff"], [1, "#c4dcfb"]], "angle": 135}, ribbons(20, 88, 0.8),
        words(look.warmth, fit(look.warmth, 41, 24), 4.5, 4, alarm if look.hot else ink, spacing=-0.05),
        words(look.title, 5.8, 6, 30, ink, 700), look.said(4.8, 6, 38, 39, quiet, alarm),
        [panel(48, 4 + i * 20, 48, 18.5, "#ffffffe0", 2) for i in range(3)],
        bars(look, 52, 40, 6.2, 20, quiet, ink, "#c0d5f0", "#0f5fc2", alarm, alarm, 2),
    )


def pixel(look):
    color = RED if look.hot else "#fff"
    digits = look.degrees if look.degrees == "–" else look.degrees.zfill(2)
    wide = 18 if digits == "–" else 40 * min(1, 2 / len(digits))
    lit, unlit, full, parts = [], [], [], []
    for i, (name, share, value, high) in enumerate(look.meters):
        y = 5 + i * 20.5
        points = [(60 + j % 10 * 3.85, y + 10.5 + j // 10 * 3.85) for j in range(20)]
        count = max(1, round(share * 20))
        (full if high else lit).extend(points[:count])
        unlit += points[count:]
        parts += [words(name, 5, 58.3, y, DIM, 500), right(value, 6, 96, y - 0.6, RED if high else "#fff")]
    groups = [shapes(shade, *discs(points, 1.5)) for shade, points in ((UNLIT, unlit), ("#fff", lit), (RED, full)) if points]
    return page(
        "#000", dot_number(digits, wide, 5, 6, color), None if digits == "–" else shapes(RED, ring(9 + wide, 9, 2.4, 1.7)), groups, parts,
        words(look.title, 6.2, 5, 39, color), look.said(5, 5, 48.5, 46, DIM, RED),
    )


def airport(look):
    alarm = "#ff8f7a"
    digits, parts = look.degrees, []
    wide = (43.2 - 1.2 * (len(digits) - 1)) / len(digits)
    for i, digit in enumerate(digits):
        parts.append(flap(digit, min(32, wide * 1.45), 4 + i * (wide + 1.2), 4, wide, 36, alarm if look.hot else CREAM))
    for i, (name, _, value, high) in enumerate(look.meters):
        y = 4 + i * 19.95
        parts += [words(name, 5, 52, y + 6.6, "#d8d1bf"), flap(value, 7.2, 74, y, 22, 18.8, alarm if high else CREAM)]
    return page(
        BOARD, parts, flap(look.title, 6, 4, 42, 43.2, 10, alarm if look.hot else YELLOW),
        look.said(4.4, 4, 53.8, 46, "#c9c2b0", alarm),
    )


def window(look):
    colors, ground = sky("hot" if look.hot else "machine")
    paper, dark = ("#ffd0a8", "#7d1c26") if look.hot else ("#ffe3b0", "#0a3f4d")
    return page(
        colors, shapes("#ffffff1c", disc(22, 24, 17.5)), shapes(paper, disc(22, 24, 14.5)), hills(*ground, 48),
        center(look.warmth, fit(look.warmth, 25, 13.5), 23, 17.2, dark, 700), words(look.title, 5.4, 6, 49.5, weight=700),
        look.said(4.8, 6, 57.5, 88, "#e6f3f0", "#ffd45c"),
        bars(look, 48, 47, 3.5, 14.6, "#fff", "#fff", "#ffffff38", paper, "#ff8f7a", "#ffd0c4"), anchor=1,
    )


THEMES = {  # And the font each one uses unless another is chosen.
    "plain": (plain, "body"), "poster": (poster, "body"), "petal": (petal, "body"), "wave": (wave, "body"),
    "pixel": (pixel, "tech"), "airport": (airport, "tech"), "window": (window, "body"),
}


def draw(settings, state):
    theme, font = THEMES[settings["theme"]]
    return set_fonts(theme(Look(state)), {"text": font if settings["font"] == "body" else settings["font"]})


def main():
    start, stop = begin()
    screen = Screen()
    busy, total = cpu_times()
    wait = FIRST_INTERVAL
    while not stop.wait(wait):
        wait = INTERVAL
        before_busy, before_total = busy, total
        busy, total = cpu_times()
        state = {
            "temperature": temperature(),
            "cpu": (busy - before_busy) / max(1, total - before_total),
            "memory": memory(),
            "disk": disk(),
            "uptime": uptime(),
            "undervoltage": undervoltage(),
        }
        screen.show([draw(widget["settings"], state) for widget in start["widgets"]])


if __name__ == "__main__":
    main()
