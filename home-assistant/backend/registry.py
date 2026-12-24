"""Reads which room each entity is in, which Home Assistant tells only over a WebSocket.

Its template API would need less code, but refuses users who are not administrators and counts that as a wrong login.
"""

import base64
import json
import os
import socket
import ssl
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

TIMEOUT = 5  # For everything together, as someone is waiting for the list.
LARGEST = 32 * 2**20
TEXT, CLOSE, PING, PONG = 1, 8, 9, 10
LISTS = ("config/entity_registry/list_for_display", "config/device_registry/list", "config/area_registry/list")


@dataclass(frozen=True)
class Entry:
    room: str = ""
    minor: bool = False  # Hidden, or only for settings and diagnostics.


class _Socket:
    """As much of a WebSocket as is needed to ask Home Assistant something."""

    def __init__(self, base):
        parts = urlsplit(base)
        secure = parts.scheme == "https"
        self._end = time.monotonic() + TIMEOUT
        self._socket = socket.create_connection((parts.hostname, parts.port or (443 if secure else 80)), TIMEOUT)
        try:
            if secure:
                self._socket = ssl.create_default_context().wrap_socket(self._socket, server_hostname=parts.hostname)
            key = base64.b64encode(os.urandom(16)).decode()
            self._socket.sendall((
                f"GET /api/websocket HTTP/1.1\r\nHost: {parts.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode())
            head = b""
            while not head.endswith(b"\r\n\r\n"):  # Byte by byte, as the first message may follow at once.
                head += self._read(1)
                if len(head) > 2**16:
                    raise ValueError("too long an answer")
            if head.split(b" ", 2)[1] != b"101":
                raise ValueError("no WebSocket")
        except BaseException:
            self.close()
            raise

    def close(self):
        self._socket.close()

    def _read(self, size):
        found = bytearray()
        while len(found) < size:
            left = self._end - time.monotonic()
            if left <= 0:
                raise TimeoutError
            self._socket.settimeout(left)
            part = self._socket.recv(min(size - len(found), 2**16))
            if not part:
                raise ConnectionError("closed")
            found += part
        return bytes(found)

    def _send(self, kind, data):
        mask = os.urandom(4)
        size = len(data)
        length = bytes([0x80 | size]) if size < 126 else bytes([0x80 | 126]) + size.to_bytes(2)
        self._socket.sendall(bytes([0x80 | kind]) + length + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def send(self, message):
        self._send(TEXT, json.dumps(message).encode())

    def receive(self):
        """The next message, which may come in several frames."""
        text = b""
        while True:
            first, size = self._read(2)
            if size >= 126:
                size = int.from_bytes(self._read(2 if size == 126 else 8))
            if size + len(text) > LARGEST:
                raise ValueError("too long a message")
            data, kind = self._read(size), first & 0x0F
            if kind == CLOSE:
                raise ConnectionError("closed")
            if kind == PING:
                self._send(PONG, data)
            elif kind != PONG:
                text += data
                if first & 0x80:
                    return json.loads(text)


def _lists(base, token):
    """The answers to LISTS, in their order."""
    connection = _Socket(base)
    try:
        connection.receive()  # It asks for the token.
        connection.send({"type": "auth", "access_token": token})
        if connection.receive()["type"] != "auth_ok":
            raise ValueError("token refused")
        for number, kind in enumerate(LISTS, 1):
            connection.send({"id": number, "type": kind})
        found = {}
        while len(found) < len(LISTS):
            answer = connection.receive()
            if answer.get("type") == "result":
                found[answer["id"]] = answer["result"]
        return [found[number] for number in range(1, len(LISTS) + 1)]
    finally:
        connection.close()


def read(base, token):
    """An Entry for each entity that Home Assistant has registered. Some, such as those from YAML, are not."""
    entities, devices, areas = _lists(base, token)
    names = {one["area_id"]: one["name"] for one in areas}
    places = {one["id"]: one.get("area_id") for one in devices}
    # An entity is in the room of its device, unless it has one of its own.
    return {
        one["ei"]: Entry(names.get(one.get("ai") or places.get(one.get("di")), ""), "ec" in one or bool(one.get("hb")))
        for one in entities["entities"]
    }
