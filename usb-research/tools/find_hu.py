#!/usr/bin/env python3
"""Find the ENET gateway and head-unit diagnostic address, read-only.

The helper sends the same UDP 6811 identification request used by the public
EntryNav tools, ignores the VIN in the reply, then asks the HU for DID 172A
(its current IPv4 address) over HSFZ/UDS on TCP 6801. It does not open a UDS
programming session, change a value or connect to the head-unit SSH service.
"""

from __future__ import annotations

import argparse
import socket
import struct
import sys
import time
from typing import Iterable, Optional, Sequence


BROADCAST = "169.254.255.255"
DISCOVERY_PORT = 6811
HSFZ_PORT = 6801
HU_ADDRESS = 0x63
TESTER_ADDRESS = 0xF4
MAX_FRAME = 1 << 20
IDENTIFY_REQUEST = bytes.fromhex("000000000011")


class ProtocolError(RuntimeError):
    """Raised when a discovery or HSFZ response is malformed."""


def local_ipv4_addresses() -> list[str]:
    addresses = set()
    try:
        for entry in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = entry[4][0]
            if not ip.startswith("127."):
                addresses.add(ip)
    except OSError:
        pass
    for probe in ("169.254.1.1", "192.168.0.1"):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect((probe, 9))
            ip = sock.getsockname()[0]
            sock.close()
            if not ip.startswith("127."):
                addresses.add(ip)
        except OSError:
            pass
    return sorted(addresses)


def parse_identification(data: bytes) -> Optional[str]:
    """Return the sender-independent response marker, or None if malformed.

    The payload contains vehicle identity data; this function deliberately does
    not decode or return it.
    """

    if len(data) < 6:
        return None
    length, control = struct.unpack(">IH", data[:6])
    if control != 0x0011 or length != len(data) - 6:
        return None
    return "identification"


def discover_gateways(source_ip: str, timeout: float) -> list[str]:
    gateways = set()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        sock.bind((source_ip, 0))
        sock.sendto(IDENTIFY_REQUEST, (BROADCAST, DISCOVERY_PORT))
        sock.settimeout(timeout)
        while True:
            try:
                data, peer = sock.recvfrom(4096)
            except (TimeoutError, socket.timeout):
                break
            if parse_identification(data):
                gateways.add(peer[0])
    finally:
        sock.close()
    return sorted(gateways)


def _recv_exact(sock: socket.socket, size: int, deadline: float) -> bytes:
    data = bytearray()
    while len(data) < size:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ProtocolError("timed out waiting for the HSFZ response")
        sock.settimeout(remaining)
        try:
            chunk = sock.recv(size - len(data))
        except (TimeoutError, socket.timeout) as exc:
            raise ProtocolError("timed out waiting for the HSFZ response") from exc
        if not chunk:
            raise ProtocolError("gateway closed the HSFZ connection")
        data.extend(chunk)
    return bytes(data)


def parse_hu_ip_response(response: bytes) -> str:
    """Decode a positive UDS ReadDataByIdentifier 172A response."""

    if len(response) < 8 or response[:4] != bytes.fromhex("62172A00"):
        raise ProtocolError("unexpected HU-IP response")
    return ".".join(str(part) for part in response[4:8])


def read_hu_ip(gateway: str, source_ip: str, timeout: float) -> str:
    """Read DID 172A through the gateway; side-effect-free apart from the read."""

    payload = bytes.fromhex("22172A")
    body = bytes((TESTER_ADDRESS, HU_ADDRESS)) + payload
    frame = struct.pack(">IH", len(body), 0x0001) + body
    deadline = time.monotonic() + timeout
    pending_deadline = time.monotonic() + max(10.0, timeout * 4)
    sock = socket.create_connection(
        (gateway, HSFZ_PORT), timeout, source_address=(source_ip, 0)
    )
    try:
        sock.sendall(frame)
        while True:
            header = _recv_exact(sock, 6, deadline)
            length, control = struct.unpack(">IH", header)
            if length > MAX_FRAME:
                raise ProtocolError("oversized HSFZ frame")
            body = _recv_exact(sock, length, deadline)
            if control == 0x0002:
                continue
            if control != 0x0001:
                raise ProtocolError(f"unexpected HSFZ control 0x{control:04X}")
            if len(body) < 3:
                raise ProtocolError("truncated HSFZ frame")
            source, target, response = body[0], body[1], body[2:]
            if (source, target) != (HU_ADDRESS, TESTER_ADDRESS):
                continue
            if response[0] == 0x7F:
                if len(response) >= 3 and response[2] == 0x78:
                    deadline = min(
                        pending_deadline, time.monotonic() + timeout
                    )
                    continue
                raise ProtocolError(
                    f"negative UDS response: {response.hex(' ')}"
                )
            return parse_hu_ip_response(response)
    finally:
        sock.close()


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Locate the ENET gateway on link-local/UDP 6811 and read the "
            "head unit's current IP via HSFZ/UDS DID 172A. Read-only."
        )
    )
    parser.add_argument(
        "--local-ip",
        help="local IPv4 address on the ENET adapter (default: 169.254.* candidates)",
    )
    parser.add_argument("--timeout", type=float, default=3.0)
    return parser.parse_args(argv)


def candidate_sources(requested: Optional[str]) -> list[str]:
    if requested:
        return [requested]
    local = [ip for ip in local_ipv4_addresses() if ip.startswith("169.254.")]
    return local or local_ipv4_addresses()


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    sources = candidate_sources(args.local_ip)
    if not sources:
        print("error: no local IPv4 address found; pass --local-ip", file=sys.stderr)
        return 2

    found = False
    for source in sources:
        try:
            gateways = discover_gateways(source, args.timeout)
        except OSError as exc:
            print(f"source={source} discovery-error={exc}", file=sys.stderr)
            continue
        for gateway in gateways:
            try:
                hu_ip = read_hu_ip(gateway, source, args.timeout)
            except (OSError, ProtocolError) as exc:
                print(
                    f"source={source} gateway={gateway} hu-ip-error={exc}",
                    file=sys.stderr,
                )
                continue
            print(f"source={source} gateway={gateway} hu_ip={hu_ip}")
            found = True
    if not found:
        print("error: no ENET gateway/head-unit found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
