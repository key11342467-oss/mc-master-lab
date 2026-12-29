"""Minimal Source RCON client for the Bounty Abyss E2E harnesses.

Kept in-tree so the ignored `.tools/` scratch dir (`.tools/rcon.py` +
`.tools/probe-server/rcon.py`) can be rebuilt from scratch:

    python -X utf8 projects/bounty-abyss/tools/e2e_probe_server.py --provision

Interface expected by e2e_v4.py / bot_playthrough.py / run_e2e.py:

    Rcon(host, port, password, timeout=5.0)   connect + authenticate
    ._send(kind, body) -> request id          (kind 2 = command, kind 3 = auth)
    ._recv_packet(timeout) -> str | None      body, or None on timeout
    .cmd(command) -> str                      send + single response, stripped
    .close()

This is the standard Source RCON wire format (little-endian int32 length,
int32 request id, int32 type, body UTF-8, two NUL bytes).
"""
from __future__ import annotations

import socket
import struct

DEFAULT_TIMEOUT = 5.0


class Rcon:
    def __init__(self, host="127.0.0.1", port=25577, password="", timeout=DEFAULT_TIMEOUT):
        self.host = str(host)
        self.port = int(port)
        self.password = str(password)
        self.timeout = float(timeout)
        self.next_id = 1
        self.sock = None
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self.sock.settimeout(self.timeout)
        try:
            self._send(3, self.password)
            pkt = self._recv_packet_full(self.timeout)
            if pkt is None:
                raise TimeoutError("RCON auth timeout")
            if pkt[0] == -1:
                raise ConnectionError("RCON authentication failed")
        except Exception:
            self.close()
            raise

    # -- wire -----------------------------------------------------------
    def _send(self, kind: int, body: str) -> int:
        if self.sock is None:
            raise ConnectionError("RCON not connected")
        rid = self.next_id
        self.next_id = (self.next_id % 0x7FFFFFFF) + 1
        payload = struct.pack("<ii", rid, kind) + body.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        return rid

    def _recv_exact(self, n: int, timeout=None):
        if self.sock is None:
            raise ConnectionError("RCON not connected")
        if timeout is not None:
            self.sock.settimeout(float(timeout))
        buf = b""
        while len(buf) < n:
            try:
                chunk = self.sock.recv(n - len(buf))
            except socket.timeout:
                if not buf:
                    return None
                raise
            if not chunk:
                raise ConnectionError("RCON connection closed")
            buf += chunk
        return buf

    def _recv_packet_full(self, timeout=None):
        """Return (request_id, kind, body) for the next packet, or None on timeout."""
        raw = self._recv_exact(4, timeout)
        if raw is None:
            return None
        (length,) = struct.unpack("<i", raw)
        if length < 10:
            raise ConnectionError(f"RCON packet too short: {length}")
        data = self._recv_exact(length, timeout)
        if data is None:
            return None
        rid, kind = struct.unpack("<ii", data[:8])
        body = data[8:-2].decode("utf-8", errors="replace")
        return rid, kind, body

    # -- API used by the harnesses --------------------------------------
    def _recv_packet(self, timeout=None):
        """Return the next response body, or None when nothing arrives in time."""
        try:
            pkt = self._recv_packet_full(timeout)
        except socket.timeout:
            return None
        if pkt is None:
            return None
        return pkt[2]

    def _recv(self, timeout=None) -> str:
        try:
            pkt = self._recv_packet_full(timeout)
        except socket.timeout:
            pkt = None
        if pkt is None:
            raise TimeoutError("RCON response timeout")
        return pkt[2]

    def cmd(self, command: str) -> str:
        self._send(2, command)
        return self._recv(self.timeout).strip()

    def close(self) -> None:
        sock, self.sock = self.sock, None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
