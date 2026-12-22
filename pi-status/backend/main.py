"""Reports how the Pi is doing. Reads only files, so it needs no network."""

import shutil
from pathlib import Path

from nookboard_plugin import GLYPHS, SKY, Screen, begin, column, flap, row, text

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


def gigabytes(count):
    return f"{count / 2**30:.{1 if count < 10 * 2**30 else 0}f}"


def amount(usage):
    return usage["used"] / usage["total"], f"{gigabytes(usage['used'])} / {gigabytes(usage['total'])}GB"


def duration(seconds):
    minutes = seconds // 60
    hours, days = minutes // 60, minutes // 60 // 24
    if days:
        return f"{days}일 {hours % 24}시간"
    return f"{hours}시간 {minutes % 60}분" if hours else f"{minutes}분"


class Look:
    """One widget: the readings, and the colors and fonts of its theme."""

    def __init__(self, settings, state, ink, quiet, accent, track, alarm, font="body", weights=(400, 600, 400)):
        self.state = state
        self.ink, self.quiet, self.accent, self.track, self.alarm = ink, quiet, accent, track, alarm
        self.font = font if settings["font"] == "body" else settings["font"]
        self.label_weight, self.value_weight, self.note_weight = weights
        temperature = state["temperature"]
        self.degrees = None if temperature is None else round(temperature)
        self.hot = temperature is not None and temperature >= HOT

    def text(self, value, size, **more):
        return text(value, size, **{"color": self.ink, "font": self.font} | more)

    def label(self, value, size, **more):
        return self.text(value, size, color=self.quiet, weight=self.label_weight, **more)

    def temperature(self, size, color, **more):
        """The number, with a small degree sign at its upper right."""
        color = self.alarm if self.hot else color
        number = "–" if self.degrees is None else str(self.degrees)
        style = {"color": color, "weight": 700, "spacing": -0.03, "line": 1} | more
        return row(self.text(number, size, **style), self.text("°", size / 2, **style), justify="center")

    def meter(self, label, share, value, **bar):
        high = share >= FULL
        head = row(
            self.label(label, 4.6),
            self.text(value, 4.6, weight=self.value_weight, color=self.alarm if high else self.ink),
            justify="between", align="baseline",
        )
        fill = {"color": self.alarm if high else self.accent, "track": self.track, "h": 2.6, "radius": 1.3}
        return column(head, {"type": "bar", "value": min(1, max(0, share)), **fill, **bar}, gap=1.4)

    def meters(self, segment=None, **more):
        bar = {"segment": segment, "radius": 0} if segment else {}
        state = self.state
        return column(
            self.meter("CPU", state["cpu"], f"{round(state['cpu'] * 100)}%", **bar),
            self.meter("메모리", *amount(state["memory"]), **bar),
            self.meter("저장 공간", *amount(state["disk"]), **bar),
            **{"justify": "evenly", "grow": 1} | more,
        )

    def side(self, content, **more):
        return column(self.label("온도", 5, **more.pop("label", {"align": "center"})), content,
                      **{"w": 33, "justify": "center", "gap": 2} | more)

    def note(self):
        if self.state["undervoltage"]:
            value, style = "전원 전압이 부족합니다", {"color": self.alarm, "weight": 700}
        else:
            value, style = f"켜진 지 {duration(self.state['uptime'])}", {"color": self.quiet, "weight": self.note_weight}
        return self.text(value, 4.4, line=1.3, align="center", **style)


def layout(look, side, meters, gap=5, pad=5, line=None, **more):
    return column(row(side, meters, gap=gap, grow=1), line, look.note(), gap=2, pad=pad, **more)


def basic(look):
    return layout(look, look.side(look.temperature(21, look.ink, weight=600)), look.meters())


def standby(look):
    return layout(look, look.side(look.temperature(21, look.accent)), look.meters(), bg="#000")


def material(look):
    side = look.side(look.temperature(21, look.accent, weight=800), bg="#9eeffd", radius=6)
    return layout(look, side, look.meters(bg="#cde7ec", radius=6, pad=[4, 0]), gap=2.5, pad=4, bg="#f5fafb")


def fluent(look):
    side = look.side(look.temperature(21, look.accent, weight=600))
    card = layout(look, side, look.meters(), gap=3.5, pad=4, line=row(h=0.2, bg="#d1d1d1"),
                  grow=1, bg="#fff", radius=2.4, shadow=True)
    return column(card, bg=SKY, pad=4)


def dot(look):
    digits = "  " if look.degrees is None else f"{min(99, max(0, look.degrees)):02}"
    number = {
        "type": "dots", "value": digits, "glyphs": GLYPHS, "color": look.alarm if look.hot else look.ink, "w": 27,
    }
    degrees = row(number, look.text("°", 10, color=look.alarm, weight=700, line=1), align="start")
    side = look.side(degrees, gap=4, align="start", label={})
    return layout(look, side, look.meters(segment=2), bg="#000")


def flip(look):
    white = {"color": "#ff8a70" if look.hot else "#f7f5ef", "weight": 700, "line": 1}
    number = "–" if look.degrees is None else str(look.degrees)
    unit = column(look.text("°", 9, **white), pad=[1.5, 1], at=[1, 0])
    side = look.side(flap(look.text(number, 21, spacing=-0.03, **white), 35, unit))
    return layout(look, side, look.meters(), bg="#f2b632")


THEMES = {
    "basic": (basic, {"ink": "fg", "quiet": "muted", "accent": "fg", "track": "#7f7f7f4d", "alarm": "#ff8a80"}),
    "standby": (standby, {
        "ink": "#fff", "quiet": "#a1a1a6", "accent": "#ff9f0a", "track": "#2c2c2e", "alarm": "#ff6961",
        "weights": (600, 600, 600),
    }),
    "material": (material, {
        "ink": "#051f23", "quiet": "#3f484a", "accent": "#006876", "track": "#a9ccd2", "alarm": "#ba1a1a",
        "font": "square", "weights": (700, 700, 700),
    }),
    "fluent": (fluent, {
        "ink": "#242424", "quiet": "#616161", "accent": "#0f6cbd", "track": "#e0e0e0", "alarm": "#c50f1f",
    }),
    "dot": (dot, {
        "ink": "#fff", "quiet": "#a3a3a3", "accent": "#fff", "track": "#262626", "alarm": "#ff4538", "font": "tech",
    }),
    "flip": (flip, {
        "ink": "#1d1b16", "quiet": "#3d3414", "accent": "#1d1b16", "track": "#c99420", "alarm": "#8f1408",
        "font": "tech", "weights": (700, 700, 700),
    }),
}


def draw(settings, state):
    theme, style = THEMES[settings["theme"]]
    return theme(Look(settings, state, **style))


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
