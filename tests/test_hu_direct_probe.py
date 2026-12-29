#!/usr/bin/env python3
"""Offline/synthetic tests for tools/hu_direct_probe.py (no vehicle needed)."""

from __future__ import annotations

import importlib.util
import json
import socket
import struct
import subprocess
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "hu_direct_probe.py"
SPEC = importlib.util.spec_from_file_location("hu_direct_probe", TOOL)
probe = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(probe)


def dlt_frame(payload: bytes, msin: int = 0x26, with_serial: bool = True) -> bytes:
    extras = b"ECU\x00" + b"\x00" * 4
    ext = bytes((msin, 1)) + b"APP\x00" + b"CON\x00"
    length = 4 + len(extras) + len(ext) + len(payload)
    frame = bytes((0x35, 0)) + struct.pack(">H", length) + extras + ext + payload
    return (b"DLS\x01" if with_serial else b"") + frame


def positive_version_payload(version: bytes) -> bytes:
    return struct.pack("<I", 0x13) + b"\x00" + struct.pack("<I", len(version)) + version


class DltEncodingTests(unittest.TestCase):
    def test_request_matches_dlt_client_layout(self) -> None:
        req = probe.encode_dlt_service_request(0x13)
        self.assertEqual(len(req), 26)
        self.assertEqual(req.hex(), "3500001a4543550000000000160141505000434f4e0013000000")
        # Standard header, WEID+WTMS extras, extended header, service id.
        self.assertEqual(req[0], 0x35)
        self.assertEqual(int.from_bytes(req[2:4], "big"), 26)
        self.assertEqual(req[12:14], bytes((0x16, 1)))
        self.assertEqual(req[22:], b"\x13\x00\x00\x00")

    def test_decode_serial_header_response(self) -> None:
        version = b"dlt-daemon 2.13.0\x00"
        msgs = probe.DltStreamDecoder().feed(
            dlt_frame(positive_version_payload(version), with_serial=True)
        )
        self.assertEqual(len(msgs), 1)
        msg = msgs[0]
        self.assertEqual(msg["mstp"], 3)
        self.assertEqual(msg["mtin"], 2)
        self.assertEqual(msg["service_id"], 0x13)
        self.assertEqual(msg["status"], 0)
        self.assertEqual(msg["software_version"], version.decode())

    def test_decode_without_serial_header_and_fragmented(self) -> None:
        frame = dlt_frame(positive_version_payload(b"2.13.0"), with_serial=False)
        dec = probe.DltStreamDecoder()
        self.assertEqual(dec.feed(frame[:7]), [])
        msgs = dec.feed(frame[7:])
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["software_version"], "2.13.0")

    def test_log_text_runs(self) -> None:
        # Minimal DLT log extended header, then type-info-like bytes + ASCII.
        extras = b"ECU\x00" + b"\x00" * 4
        ext = bytes((0x00, 1)) + b"DLTD\x00" + b"DAEM\x00"
        payload = b"\x40\x00\x00\x00startup complete"
        length = 4 + len(extras) + len(ext) + len(payload)
        raw = bytes((0x35, 0)) + struct.pack(">H", length) + extras + ext + payload
        msgs = probe.DltStreamDecoder().feed(raw)
        self.assertEqual(msgs[0]["mstp"], 0)
        self.assertIn("startup complete", msgs[0]["text_runs"])


class MockDltServer(threading.Thread):
    def __init__(self, version: bytes):
        super().__init__(daemon=True)
        self.version = version
        self.received = b""
        self.ready = threading.Event()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]

    def run(self) -> None:
        self.ready.set()
        conn, _ = self.sock.accept()
        with conn:
            conn.settimeout(3)
            try:
                self.received = conn.recv(4096)
            except socket.timeout:
                pass
            conn.sendall(dlt_frame(positive_version_payload(self.version)))
            # Keep the socket open briefly in case the client reads again.
            import time
            time.sleep(0.2)

    def stop(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class IntegrationTests(unittest.TestCase):
    def test_scan_detects_synthetic_open_port(self) -> None:
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]

        def accept_one() -> None:
            conn, _ = listener.accept()
            conn.close()

        t = threading.Thread(target=accept_one, daemon=True)
        t.start()
        result = subprocess.run(
            [sys.executable, str(TOOL), "scan", "--target", "127.0.0.1",
             "--local-ip", "127.0.0.1", "--ports", str(port), "--timeout", "1"],
            text=True, capture_output=True, check=False, timeout=20,
        )
        listener.close()
        t.join(timeout=2)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn(f"OPEN {port}", result.stdout)
        self.assertIn("Saved:", result.stdout)

    def test_dlt_version_mock(self) -> None:
        server = MockDltServer(b"dlt-daemon 2.13.0\x00")
        server.start()
        result = subprocess.run(
            [sys.executable, str(TOOL), "dlt-version", "--target", "127.0.0.1",
             "--local-ip", "127.0.0.1", "--port", str(server.port),
             "--timeout", "1", "--seconds", "2", "--stop-on-response"],
            text=True, capture_output=True, check=False, timeout=20,
        )
        server.join(timeout=3)
        server.stop()
        self.assertEqual(server.received, probe.encode_dlt_service_request(0x13))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("dlt-daemon 2.13.0", result.stdout)
        self.assertIn("No GET_SOFTWARE_VERSION response", result.stdout) if False else None


if __name__ == "__main__":
    unittest.main(verbosity=2)
