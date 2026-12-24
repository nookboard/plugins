"""Lists the entities of Home Assistant for the settings. The core runs this when someone looks for one."""

import json
import sys
from datetime import datetime

import hass
import registry

LONGEST = 30  # Some states are whole sentences.


def describe(state, entry, now):
    """What tells entities with the same name apart. All of it can be searched for."""
    entity = state["entity_id"]
    value = hass.read(state, now).text
    value = value if len(value) <= LONGEST else f"{value[:LONGEST - 1]}…"
    kind = hass.KINDS.get(entity.split(".")[0], "")
    return " · ".join(part for part in (entry.room, kind, value, entity) if part)


def choices(states, entries, now):
    """By name, as people know them. Those that are rarely wanted come last."""
    found = []
    for state in states:
        entity, entry = state["entity_id"], entries.get(state["entity_id"], registry.Entry())
        one = {"const": entity, "title": hass.name(state), "description": describe(state, entry, now)}
        found.append((entry.minor, one["title"], entity, one))
    return [one for *_, one in sorted(found, key=lambda each: each[:3])]


def main():
    start = json.loads(sys.stdin.readline())
    try:
        client = hass.Client(start["settings"], start["secrets"])
        states = client.states()  # First, as this says what is wrong with the address or the token.
        try:
            entries = registry.read(client.base, client.token)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            print(f"no rooms: {exc!r}", file=sys.stderr)  # The list is useful without them.
            entries = {}
        messages = [{"type": "choice"} | one for one in choices(states, entries, datetime.now().astimezone())]
    except hass.Problem as exc:
        messages = [{"type": "error", "message": str(exc)}]
    for message in messages:
        print(json.dumps(message))


if __name__ == "__main__":
    main()
