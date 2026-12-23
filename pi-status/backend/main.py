"""Reports how the Pi is doing. Reads only files, so it needs no network."""

import shutil
from datetime import datetime
from pathlib import Path

import nookboard_themes
from nookboard_plugin import Screen, begin
from nookboard_scene import set_fonts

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
        self.degrees = "–" if temperature is None else f"{round(temperature)}°"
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


def arrange(theme, look, hour, tall):
    warm, noted = theme.alarm if look.hot else None, theme.alarm if look.weak else theme.quiet
    if tall:
        left, width, top, step, name_size, size = 7, 86, 51, 20.5, 7.6, 9
        parts = [
            theme.number(look.degrees, 7, 3, 62, 23, warm), theme.text(look.title, 8, 7, 30, warm),
            theme.text(look.note, 6.8, 7, 40, noted, 600, w=88),
        ]
    else:
        left, width, top, step, name_size, size = 58.5, 37.65, 5, 20.5, 5, 6
        parts = [
            theme.number(look.degrees, 5, 6, 40, 26, warm), theme.text(look.title, 6.2, 5, 39, warm),
            theme.text(look.note, 5, 5, 48.5, noted, 700 if look.weak else 600, w=46, wrap=True, line=1.2),
        ]
    for i, (name, share, value, high) in enumerate(look.meters):
        y, color = top + i * step, theme.alarm if high else None
        parts += [
            theme.text(name, name_size, left - 0.2, y, theme.quiet, 500),
            theme.right(value, size, left + width - 0.15, y - (size - name_size) * 0.6, color),
            theme.meter(share, left, y + (10.6 if tall else 9), width, color),
        ]
    return theme.page(*parts, hour=hour, tall=tall)


def draw(settings, state, hour=12, tall=False):
    theme = nookboard_themes.get(settings["theme"])
    view = arrange(theme, Look(state), hour, tall)
    return set_fonts(view, {"text": theme.font if settings["font"] == "body" else settings["font"]})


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
        screen.show([
            draw(widget["settings"], state, datetime.now().hour, widget.get("columns", 1) > 1)
            for widget in start["widgets"]
        ])


if __name__ == "__main__":
    main()
