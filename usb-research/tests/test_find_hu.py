"""Offline tests for the read-only ENET discovery helper."""

import struct
import unittest
from pathlib import Path
import sys


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import find_hu  # noqa: E402


class DiscoveryTests(unittest.TestCase):
    def test_identifies_valid_broadcast_reply_without_reading_body(self):
        body = b"identity BMWVIN TESTVALUE"
        packet = struct.pack(">IH", len(body), 0x0011) + body
        self.assertEqual(find_hu.parse_identification(packet), "identification")

    def test_rejects_wrong_control_marker(self):
        body = b"identity BMWVIN TESTVALUE"
        packet = struct.pack(">IH", len(body), 0x0012) + body
        self.assertIsNone(find_hu.parse_identification(packet))

    def test_rejects_truncated_reply(self):
        self.assertIsNone(find_hu.parse_identification(b"\x00\x00\x00"))

    def test_reads_hsfz_framed_hu_ip(self):
        response = bytes.fromhex("62172A00 A9FEA968")
        body = bytes((find_hu.HU_ADDRESS, find_hu.TESTER_ADDRESS)) + response
        frame = struct.pack(">IH", len(body), 0x0001) + body
        reader = _FakeSocket(frame)
        original = find_hu.socket.create_connection
        find_hu.socket.create_connection = lambda *args, **kwargs: reader
        try:
            self.assertEqual(
                find_hu.read_hu_ip("192.0.2.1", "192.0.2.2", 1.0),
                "169.254.169.104",
            )
        finally:
            find_hu.socket.create_connection = original
        self.assertEqual(reader.sent[:6], struct.pack(">IH", 5, 0x0001))
        self.assertEqual(reader.sent[6:], bytes.fromhex("F46322172A"))

    def test_rejects_negative_uds_response(self):
        with self.assertRaises(find_hu.ProtocolError):
            find_hu.parse_hu_ip_response(bytes.fromhex("7F2231"))

    def test_pending_uds_response_is_retried(self):
        pending = bytes.fromhex("7F2278")
        positive = bytes.fromhex("62172A00 A9FEA968")
        frames = b""
        for response in (pending, positive):
            body = bytes((find_hu.HU_ADDRESS, find_hu.TESTER_ADDRESS)) + response
            frames += struct.pack(">IH", len(body), 0x0001) + body
        reader = _FakeSocket(frames)
        original = find_hu.socket.create_connection
        find_hu.socket.create_connection = lambda *args, **kwargs: reader
        try:
            self.assertEqual(
                find_hu.read_hu_ip("192.0.2.1", "192.0.2.2", 1.0),
                "169.254.169.104",
            )
        finally:
            find_hu.socket.create_connection = original


class _FakeSocket:
    def __init__(self, response):
        self.response = response
        self.sent = b""
        self.timeout = None

    def sendall(self, data):
        self.sent = data

    def recv(self, size):
        chunk, self.response = self.response[:size], self.response[size:]
        return chunk

    def settimeout(self, timeout):
        self.timeout = timeout

    def close(self):
        pass


if __name__ == "__main__":
    unittest.main()
