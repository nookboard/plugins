"""Lists the entities of Home Assistant for the settings. The core runs this when someone looks for one."""

import json
import sys

import hass


def choices(states):
    """By name, as people know them."""
    found = [{"const": one["entity_id"], "title": hass.name(one), "description": one["entity_id"]} for one in states]
    return sorted(found, key=lambda one: (one["title"], one["const"]))


def main():
    start = json.loads(sys.stdin.readline())
    try:
        messages = [{"type": "choice"} | one for one in choices(hass.Client(start["settings"], start["secrets"]).states())]
    except hass.Problem as exc:
        messages = [{"type": "error", "message": str(exc)}]
    for message in messages:
        print(json.dumps(message))


if __name__ == "__main__":
    main()
