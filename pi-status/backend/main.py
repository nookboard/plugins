"""Reports how the Pi is doing. Reads only files, so it needs no network."""

import json
import shutil
import sys
import threading
from pathlib import Path

INTERVAL = 5
FIRST_INTERVAL = 0.5  # CPU use is measured between two readings, so the first one takes this long.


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


def main():
    sys.stdin.readline()
    stop = threading.Event()
    threading.Thread(target=lambda: (sys.stdin.read(), stop.set()), daemon=True).start()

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
        print(json.dumps({"type": "state", "state": state}), flush=True)


main()
