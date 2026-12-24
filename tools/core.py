"""The core next to this repository, as far as the tests and tools need it.

Its server checks views and manifests, so they are judged as they will be on a Pi. Build it once with
`cargo build --release` in the core's folder, or name another one in NOOKBOARD_SERVER.
"""

import atexit
import functools
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[2] / "core"
SDK = CORE / "nookboard/sdk"  # What every backend can import.
MAX_LINE = 64 * 2**10  # Longer messages of a backend are not read.

sys.path[:0] = [str(CORE), str(SDK)]


def server() -> str:
    """The newest one that was built."""
    if named := os.environ.get("NOOKBOARD_SERVER"):
        return named
    places = CORE / "target/release/nookboard", CORE / "target/debug/nookboard", CORE / f"bin/{platform.machine()}/nookboard"
    built = [place for place in places if place.is_file()]
    if not built:
        sys.exit(f"build the server of the core first: cd {CORE} && cargo build --release")
    return str(max(built, key=lambda place: place.stat().st_mtime))


@functools.cache
def _checker() -> subprocess.Popen:
    process = subprocess.Popen([server(), "check-view"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    atexit.register(process.communicate)
    return process


def check_view(view: object) -> dict:
    """The view as the display gets it, with all defaults filled in. Raises ValueError if it is not a valid one."""
    process = _checker()
    process.stdin.write(json.dumps(view).encode() + b"\n")
    process.stdin.flush()
    answer = json.loads(process.stdout.readline())
    if "error" in answer:
        raise ValueError(answer["error"])
    return answer["view"]


def read_plugin(folder: Path) -> dict:
    """The manifest of a plugin, with all defaults filled in. Raises ValueError if the core cannot use the plugin."""
    done = subprocess.run([server(), "check-plugin", folder], capture_output=True, text=True)
    answer = json.loads(done.stdout)
    if "error" in answer:
        raise ValueError(answer["error"])
    return answer["plugin"]
