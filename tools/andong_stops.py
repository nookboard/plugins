"""Writes andong-bus/stops.json, the stops to choose from in the settings. Run it again when stops change.

python3 tools/andong_stops.py
"""

import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent.parent / "andong-bus"
sys.path.insert(0, str(ROOT / "backend"))

import arrivals  # noqa: E402

REQUESTS = 4  # At the same time. Go easy on the site.


def choices(stops, routes):
    """Stops on both sides of a road share a name, so say where most buses go next."""
    following = defaultdict(Counter)
    for route in routes:
        for here, after in zip(route, [*route[1:], None]):
            following[here["serviceId"]][after["stopName"] if after else None] += 1
    found = []
    for number, stop in stops.items():
        if number not in following:
            continue  # No bus stops here.
        names = [name for name, _ in following[number].most_common() if name and name != stop.name]
        where = f"다음 {names[0]}" if names else "종점"
        found.append({"const": number, "title": stop.name, "description": f"{where} · {number}"})
    return sorted(found, key=lambda choice: (choice["title"], choice["const"]))


def main():
    ids = sorted({row["routeId"] for row in arrivals.fetch("/hp/busTimetable")})
    with ThreadPoolExecutor(REQUESTS) as pool:
        routes = list(pool.map(lambda id: arrivals.fetch(f"/bus/routes/{id}/stops", locale="ko"), ids))
    found = choices(arrivals.load_stops(), routes)
    lines = ",\n".join(json.dumps(choice, ensure_ascii=False) for choice in found)
    (ROOT / "stops.json").write_text(f"[\n{lines}\n]\n")
    print(f"{len(found)} stops on {len(routes)} routes")


if __name__ == "__main__":
    main()
