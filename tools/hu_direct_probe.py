#!/usr/bin/env python3
"""Direct EntryNav1 USB-Ethernet probe (read-mostly, no exploit payloads).

Designed for the HU address used by the field-hybrid/debug firewall profiles:
192.168.0.2/24.  The client side is normally 192.168.0.1/24 on the same
USB-Ethernet adapter.  This tool never contacts the gateway, never uses fuzz
payloads, and only performs TCP connects, passive banner reads, and one
read-only DLT control request (GET_SOFTWARE_VERSION).

Examples:
    python3 tools/hu_direct_probe.py preflight
    python3 tools/hu_direct_probe.py scan --preset hybrid
    python3 tools/hu_direct_probe.py scan --preset all-known --grab
    python3 tools/hu_direct_probe.py dlt-version
    python3 tools/hu_direct_probe.py dlt-capture --seconds 20

Outputs are written below reports/private/ by default.
"""

from __future__ import annotations

import argparse
import errno
import json
import os
import select
import socket
import struct
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = "192.168.0.2"
DEFAULT_LOCAL_IP = "192.168.0.1"
DEFAULT_OUTDIR = ROOT / "reports" / "private"

# From the community disassembly of debug_mode_manager and the fw-*-mode-v4
# profiles.  These are targets to confirm on the car, not a claim that every
# one is bound to usbDLink0.
PORT_GROUPS: dict[str, set[int]] = {
    "hybrid": {3490, 3804, 3806},
    "debug": {22, 1038, 3490, 20000, 20002, 65200},
    "speech-input": {48925},
    "navigation-input": {41984, 39370, 56366, 38707, 40440, 46329, 52668, 38559},
    "conn-static-input": {59524, 36682, 47925, 43100},
    "other-common": {23, 80, 443, 6801, 13400},
}
PORT_DESCRIPTIONS = {
    22: "sshd (debug mode only)",
    23: "telnet (unexpected)",
    80: "http (unexpected)",
    443: "https (unexpected)",
    1038: "debug-mode listener",
    3490: "dlt-daemon (GENIVI DLT)",
    3804: "unknown / firewall-allowed in field-hybrid",
    3806: "unknown / firewall-allowed in field-hybrid",
    48925: "speech-input chain / HARMAN DSI candidate",
    20000: "debug-mode listener",
    20002: "debug-mode listener",
    65200: "debug-mode listener",
    6801: "BMW HSFZ / UDS (gateway-side normally)",
    13400: "DoIP (not expected on EntryNav1)",
}


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def port_list(preset: str) -> list[int]:
    if preset == "hybrid":
        names = ("hybrid", "speech-input", "navigation-input", "conn-static-input")
    elif preset == "all-known":
        names = ("hybrid", "debug", "speech-input", "navigation-input",
                 "conn-static-input", "other-common")
    else:
        names = tuple(PORT_GROUPS)
    ports: set[int] = set()
    for name in names:
        ports.update(PORT_GROUPS[name])
    return sorted(ports)


def local_ip_is_configured(ip: str) -> bool:
    """Return True if ip can be bound as a local source address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((ip, 0))
        return True
    except OSError:
        return False
    finally:
        s.close()


def human_bytes(data: bytes, limit: int = 96) -> str:
    shown = data[:limit]
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in shown)
    suffix = "..." if len(data) > limit else ""
    return f"hex={shown.hex()}{suffix} ascii={text}{suffix}"


# ---------------------------------------------------------------------------
# DLT v1 framing helpers
# ---------------------------------------------------------------------------

SERIAL_HEADER = b"DLS\x01"
DLT_HTYP_UEH = 0x01
DLT_HTYP_MSBF = 0x02
DLT_HTYP_WEID = 0x04
DLT_HTYP_WSID = 0x08
DLT_HTYP_WTMS = 0x10
DLT_HTYP_VERSION1 = 0x20
DLT_CONTROL_REQUEST = 0x16  # type=0x03, mtin=0x01 -> (3 << 1) | (1 << 4)
DLT_CONTROL_RESPONSE = 0x26  # type=0x03, mtin=0x02
SERVICE_NAMES = {
    0x01: "SET_LOG_LEVEL",
    0x02: "SET_TRACE_STATUS",
    0x03: "GET_LOG_INFO",
    0x04: "GET_DEFAULT_LOG_LEVEL",
    0x09: "SET_VERBOSE_MODE",
    0x0C: "GET_LOCAL_TIME",
    0x13: "GET_SOFTWARE_VERSION",
    0x14: "MESSAGE_BUFFER_OVERFLOW",
}


def encode_dlt_service_request(service_id: int) -> bytes:
    """Build the same wire bytes as dlt_client_send_ctrl_msg() for a service.

    Standard header: HTYP=0x35 (v1, extended header, ECU id, timestamp),
    MCNT=0, LEN=big-endian 26.  Extra parameters: ECU id + timestamp.  Then
    the extended header and a little-endian uint32 service id.  The request is
    a control REQUEST (MSIN 0x16), not a log injection.
    """
    ecu = b"ECU\x00"
    timestamp = b"\x00\x00\x00\x00"  # unused by GET_SOFTWARE_VERSION
    apid = b"APP\x00"
    ctid = b"CON\x00"
    data = struct.pack("<I", service_id)
    ext_header = bytes((DLT_CONTROL_REQUEST, 1)) + apid + ctid
    extras = ecu + timestamp
    length = 4 + len(extras) + len(ext_header) + len(data)
    std_header = bytes((0x35, 0x00)) + struct.pack(">H", length)
    return std_header + extras + ext_header + data


def printable_runs(data: bytes, minimum: int = 4) -> list[str]:
    runs: list[str] = []
    start: int | None = None
    for i, b in enumerate(data + b"\x00"):
        if 32 <= b < 127 or b in (9, 10, 13):
            if start is None:
                start = i
        else:
            if start is not None and i - start >= minimum:
                text = data[start:i].decode("ascii", "replace").replace("\r", "")
                runs.append(text)
            start = None
    return runs


def parse_dlt_message(raw: bytes) -> dict:
    """Decode one DLT v1 message (without a storage header)."""
    htyp = raw[0]
    mcnt = raw[1]
    msbf = bool(htyp & DLT_HTYP_MSBF)
    endian = "big" if msbf else "little"
    off = 4
    ecu = session = timestamp = None
    if htyp & DLT_HTYP_WEID:
        ecu = raw[off:off + 4].split(b"\x00", 1)[0].decode("ascii", "replace")
        off += 4
    if htyp & DLT_HTYP_WSID:
        session = int.from_bytes(raw[off:off + 4], endian)
        off += 4
    if htyp & DLT_HTYP_WTMS:
        timestamp = int.from_bytes(raw[off:off + 4], endian)
        off += 4
    msin = None
    apid = ctid = None
    if htyp & DLT_HTYP_UEH:
        msin = raw[off]
        # noar = raw[off + 1]
        apid = raw[off + 2:off + 6].split(b"\x00", 1)[0].decode("ascii", "replace")
        ctid = raw[off + 6:off + 10].split(b"\x00", 1)[0].decode("ascii", "replace")
        off += 10
    payload = raw[off:]
    mstp = ((msin & 0x0E) >> 1) if msin is not None else None
    mtin = ((msin & 0xF0) >> 4) if msin is not None else None
    msg: dict = {
        "htyp": htyp,
        "mcnt": mcnt,
        "length": len(raw),
        "ecuid": ecu,
        "session": session,
        "timestamp": timestamp,
        "msin": msin,
        "mstp": mstp,
        "mtin": mtin,
        "apid": apid,
        "ctid": ctid,
        "payload_hex": payload[:64].hex(),
        "payload_len": len(payload),
    }
    if mstp == 3 and payload:
        service = int.from_bytes(payload[:4], endian)
        msg["service_id"] = service
        msg["service_name"] = SERVICE_NAMES.get(service, f"0x{service:x}")
        if len(payload) >= 5:
            msg["status"] = payload[4]
        if (mtin == 2 and service == 0x13 and len(payload) >= 9):
            length = int.from_bytes(payload[5:9], endian)
            value = payload[9:9 + length]
            msg["software_version"] = value.decode("utf-8", "replace")
            msg["software_version_hex"] = value.hex()
    elif mstp == 0:  # log message; show printable fragments, not a full decoder
        text = printable_runs(payload)
        if text:
            msg["text_runs"] = text[:8]
    return msg


class DltStreamDecoder:
    """Incrementally split a TCP DLT stream into messages."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.bad_bytes = 0
        self.raw_bytes = 0

    def feed(self, data: bytes) -> list[dict]:
        self.buf.extend(data)
        self.raw_bytes += len(data)
        messages: list[dict] = []
        while True:
            if not self.buf:
                break
            # Optional 4-byte serial header may or may not precede each frame.
            if self.buf.startswith(SERIAL_HEADER):
                if len(self.buf) < 4:
                    break
                del self.buf[:4]
                continue
            if len(self.buf) < 4:
                break
            htyp = self.buf[0]
            length = int.from_bytes(self.buf[2:4], "big")
            if ((htyp & 0xE0) != DLT_HTYP_VERSION1) or length < 4:
                # Lost sync.  Jump to a serial header if present, else drop 1.
                idx = self.buf.find(SERIAL_HEADER, 1)
                if idx < 0:
                    self.bad_bytes += len(self.buf)
                    self.buf.clear()
                else:
                    self.bad_bytes += idx
                    del self.buf[:idx]
                continue
            if len(self.buf) < length:
                break
            raw = bytes(self.buf[:length])
            del self.buf[:length]
            try:
                messages.append(parse_dlt_message(raw))
            except Exception as exc:  # keep capture alive; raw data is saved
                self.bad_bytes += 1
                messages.append({"parse_error": repr(exc), "raw_hex": raw[:64].hex()})
        return messages


def connect_tcp(target: str, port: int, local_ip: str | None, timeout: float,
                source_port: int = 0) -> socket.socket:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    if local_ip:
        s.bind((local_ip, source_port))
    s.connect((target, port))
    return s


def passive_read(sock: socket.socket, seconds: float, limit: int = 512) -> bytes:
    out = bytearray()
    deadline = time.monotonic() + seconds
    while len(out) < limit:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        readable, _, _ = select.select([sock], [], [], remaining)
        if not readable:
            break
        try:
            chunk = sock.recv(min(4096, limit - len(out)))
        except (TimeoutError, socket.timeout, BlockingIOError):
            break
        if not chunk:
            break
        out.extend(chunk)
    return bytes(out)


def write_report(prefix: str, data: dict) -> Path:
    DEFAULT_OUTDIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = DEFAULT_OUTDIR / f"{prefix}-{stamp}.json"
    path.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n")
    return path


def cmd_preflight(args: argparse.Namespace) -> int:
    configured = local_ip_is_configured(args.local_ip)
    info = {
        "kind": "preflight",
        "timestamp": iso_now(),
        "target": args.target,
        "expected_local_ip": args.local_ip,
        "local_ip_is_configured": configured,
        "guidance": [
            "Set the USB-Ethernet adapter (not Wi-Fi) to 192.168.0.1/24 with no default gateway.",
            "Code TRACE/HUTR to 01 (hybrid), read it back, and reboot before testing.",
            "If this check is false, do not interpret all-closed scan results as a firewall result.",
            "macOS example: sudo ifconfig enX inet 192.168.0.1 netmask 255.255.255.0 up",
        ],
    }
    print(json.dumps(info, indent=2))
    path = write_report("preflight", info)
    print(f"Saved: {path}")
    return 0 if configured else 2


def _probe_one(target: str, port: int, local_ip: str | None, timeout: float,
               grab: float) -> dict:
    result: dict = {"port": port, "service": PORT_DESCRIPTIONS.get(port, "unknown")}
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        if local_ip:
            s.bind((local_ip, 0))
        rc = s.connect_ex((target, port))
        if rc == 0:
            result["state"] = "open"
            if grab > 0:
                result["banner_seconds"] = grab
                result["banner"] = human_bytes(passive_read(s, grab))
        elif rc in (errno.ECONNREFUSED, errno.ECONNRESET):
            result["state"] = "closed"
            result["errno"] = rc
        elif rc in (errno.ETIMEDOUT, errno.EHOSTUNREACH, errno.ENETUNREACH,
                    errno.EHOSTDOWN, errno.EADDRNOTAVAIL):
            result["state"] = "filtered_or_no_route"
            result["errno"] = rc
        else:
            result["state"] = "other"
            result["errno"] = rc
            result["error"] = os.strerror(rc)
    except OSError as exc:
        result["state"] = "error"
        result["error"] = str(exc)
        result["errno"] = exc.errno
    finally:
        s.close()
    return result


def cmd_scan(args: argparse.Namespace) -> int:
    if not local_ip_is_configured(args.local_ip):
        print(f"[!] Local address {args.local_ip} is not configured; source bind will fail.",
              file=sys.stderr)
        if not args.allow_unbound:
            print("    Configure the USB adapter first, or pass --allow-unbound to let "
                  "the routing table choose the source.", file=sys.stderr)
            return 2
        args.local_ip = None

    ports = list(range(1, 65536)) if args.full else port_list(args.preset)
    if args.ports:
        ports = sorted({int(p) for p in args.ports.split(",") if p.strip()})
    workers = args.workers if not args.full else max(args.workers, 256)
    started = time.monotonic()
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_probe_one, args.target, p, args.local_ip,
                               args.timeout, args.grab) for p in ports]
        for fut in as_completed(futures):
            results.append(fut.result())
    results.sort(key=lambda x: x["port"])
    elapsed = round(time.monotonic() - started, 2)
    open_results = [r for r in results if r["state"] == "open"]
    report = {
        "kind": "tcp_connect_scan",
        "timestamp": iso_now(),
        "target": args.target,
        "source_ip": args.local_ip,
        "preset": "full" if args.full else args.preset,
        "ports_tested": len(ports),
        "elapsed_seconds": elapsed,
        "open_ports": [r["port"] for r in open_results],
        "results": results,
    }
    print(f"Target {args.target} via {args.local_ip or 'routing table'}; {len(ports)} ports; {elapsed}s")
    if not open_results:
        print("No open TCP ports in this set.")
    for r in open_results:
        print(f"  OPEN {r['port']:5d}  {r['service']}")
        if "banner" in r:
            print(f"       {r['banner']}")
    states = Counter(r["state"] for r in results)
    print("Summary:", dict(states))
    path = write_report("tcp-scan", report)
    print(f"Saved: {path}")
    return 0


def cmd_dlt_version(args: argparse.Namespace) -> int:
    if not local_ip_is_configured(args.local_ip):
        if not args.allow_unbound:
            print(f"[!] {args.local_ip} is not configured on a local interface. "
                  "Configure the USB adapter first.", file=sys.stderr)
            return 2
        args.local_ip = None
    s = connect_tcp(args.target, args.port, args.local_ip, args.timeout)
    s.setblocking(False)
    decoder = DltStreamDecoder()
    raw = bytearray()
    messages: list[dict] = []
    response: dict | None = None
    request = encode_dlt_service_request(0x13)
    # We deliberately send one GET_SOFTWARE_VERSION request only.  There is no
    # log-level change, injection, logstorage, or malformed length in this path.
    sent = s.send(request)
    deadline = time.monotonic() + args.seconds
    try:
        while time.monotonic() < deadline:
            readable, _, _ = select.select([s], [], [], 0.25)
            if not readable:
                if response is not None and args.stop_on_response:
                    break
                continue
            try:
                chunk = s.recv(65536)
            except BlockingIOError:
                continue
            if not chunk:
                break
            raw.extend(chunk)
            for msg in decoder.feed(chunk):
                messages.append(msg)
                if msg.get("msin") == DLT_CONTROL_RESPONSE and msg.get("service_id") == 0x13:
                    response = msg
            if response is not None and args.stop_on_response:
                break
    finally:
        s.close()

    log_messages = [m for m in messages if m.get("mstp") == 0]
    # Startup logs are often buffered in the daemon, so even a short capture
    # can reveal the dlt-daemon version and service names.  Keep this bounded.
    interesting: list[dict] = []
    for m in log_messages:
        runs = m.get("text_runs") or []
        text = " | ".join(runs)
        if any(k in text.lower() for k in ("dlt", "daemon", "version", "start")):
            interesting.append({"apid": m.get("apid"), "ctid": m.get("ctid"),
                                "text": text[:500]})
        if len(interesting) >= args.max_examples:
            break

    report = {
        "kind": "dlt_get_software_version",
        "timestamp": iso_now(),
        "target": args.target,
        "port": args.port,
        "source_ip": args.local_ip,
        "request_hex": request.hex(),
        "bytes_sent": sent,
        "bytes_received": len(raw),
        "decoded_messages": len(messages),
        "parse_errors": decoder.bad_bytes,
        "software_version_response": response,
        "log_messages": len(log_messages),
        "interesting_log_examples": interesting,
        "first_messages": messages[:12],
        "raw_file": None,
    }
    DEFAULT_OUTDIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = DEFAULT_OUTDIR / f"dlt-query-{stamp}.bin"
    raw_path.write_bytes(bytes(raw))
    report["raw_file"] = str(raw_path)
    path = write_report("dlt-query", report)
    print(f"Connected to {args.target}:{args.port} via {args.local_ip or 'routing table'}")
    print(f"Sent GET_SOFTWARE_VERSION ({len(request)} bytes): {request.hex()}")
    print(f"Received {len(raw)} bytes; decoded {len(messages)} DLT messages; "
          f"{len(log_messages)} logs; parse errors {decoder.bad_bytes}")
    if response is not None:
        print("Response:", json.dumps(response, sort_keys=True))
    else:
        print("No GET_SOFTWARE_VERSION response was decoded before the deadline.")
    for item in interesting:
        print(f"  LOG {item['apid']}/{item['ctid']}: {item['text']}")
    print(f"Raw capture: {raw_path}")
    print(f"Report: {path}")
    return 0


def cmd_dlt_capture(args: argparse.Namespace) -> int:
    if not local_ip_is_configured(args.local_ip):
        if not args.allow_unbound:
            print(f"[!] {args.local_ip} is not configured on a local interface.", file=sys.stderr)
            return 2
        args.local_ip = None
    s = connect_tcp(args.target, args.port, args.local_ip, args.timeout)
    s.setblocking(False)
    decoder = DltStreamDecoder()
    DEFAULT_OUTDIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = DEFAULT_OUTDIR / f"dlt-capture-{stamp}.bin"
    messages: list[dict] = []
    raw_bytes = 0
    started = time.monotonic()
    deadline = None if args.seconds <= 0 else started + args.seconds
    control_responses: list[dict] = []
    apid_ctid: Counter[str] = Counter()
    logs_with_text: list[dict] = []
    try:
        with raw_path.open("wb") as raw_file:
            while deadline is None or time.monotonic() < deadline:
                readable, _, _ = select.select([s], [], [], 0.25)
                if not readable:
                    continue
                try:
                    chunk = s.recv(65536)
                except BlockingIOError:
                    continue
                if not chunk:
                    break
                raw_file.write(chunk)
                raw_file.flush()
                raw_bytes += len(chunk)
                for msg in decoder.feed(chunk):
                    messages.append(msg)
                    if msg.get("mstp") == 0:
                        key = f"{msg.get('apid')}/{msg.get('ctid')}"
                        apid_ctid[key] += 1
                        text = " | ".join(msg.get("text_runs") or [])
                        if text and len(logs_with_text) < 300:
                            logs_with_text.append({
                                "apid": msg.get("apid"), "ctid": msg.get("ctid"),
                                "text": text[:1000],
                            })
                    elif msg.get("mstp") == 3:
                        control_responses.append(msg)
    except KeyboardInterrupt:
        pass
    finally:
        s.close()

    summary = {
        "kind": "dlt_capture",
        "timestamp": iso_now(),
        "target": args.target,
        "port": args.port,
        "seconds": round(time.monotonic() - started, 2),
        "raw_bytes": raw_bytes,
        "raw_file": str(raw_path),
        "decoded_messages": len(messages),
        "parse_errors": decoder.bad_bytes,
        "apid_ctid_counts": dict(apid_ctid.most_common()),
        "control_responses": control_responses[:50],
        "log_examples": logs_with_text,
    }
    path = write_report("dlt-capture-summary", summary)
    print(f"Captured {raw_bytes} bytes, decoded {len(messages)} messages "
          f"in {summary['seconds']}s; parse errors: {decoder.bad_bytes}")
    print("Top APID/CTID counts:", dict(apid_ctid.most_common(15)))
    for item in logs_with_text[:40]:
        print(f"  {item['apid']}/{item['ctid']}: {item['text'][:400]}")
    if len(logs_with_text) > 40:
        print(f"  ... {len(logs_with_text) - 40} more text-bearing logs in the summary")
    print(f"Raw capture: {raw_path}")
    print(f"Summary: {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--target", default=DEFAULT_TARGET)
        sp.add_argument("--local-ip", default=DEFAULT_LOCAL_IP,
                        help="source IP on the USB-Ethernet adapter (default 192.168.0.1)")
        sp.add_argument("--allow-unbound", action="store_true",
                        help="do not fail if local-ip is absent; use routing table")

    pre = sub.add_parser("preflight", help="check whether 192.168.0.1 is assigned locally")
    common(pre)
    pre.set_defaults(func=cmd_preflight)

    sc = sub.add_parser("scan", help="TCP connect scan of the direct HU interface")
    common(sc)
    sc.add_argument("--preset", choices=["hybrid", "all-known", "all"], default="hybrid",
                    help="hybrid = 3490/3804/3806 + all interface-agnostic chains")
    sc.add_argument("--ports", help="comma-separated explicit port list; overrides --preset")
    sc.add_argument("--full", action="store_true", help="scan TCP 1..65535 (slow; filtered ports time out)")
    sc.add_argument("--timeout", type=float, default=0.35)
    sc.add_argument("--workers", type=int, default=96)
    sc.add_argument("--grab", type=float, default=0.0,
                    help="passively read at most 512 bytes for N seconds from open ports")
    sc.set_defaults(func=cmd_scan)

    dv = sub.add_parser("dlt-version",
                        help="send one DLT GET_SOFTWARE_VERSION request and keep the raw stream")
    common(dv)
    dv.add_argument("--port", type=int, default=3490)
    dv.add_argument("--timeout", type=float, default=3.0)
    dv.add_argument("--seconds", type=float, default=5.0)
    dv.add_argument("--max-examples", type=int, default=40)
    dv.add_argument("--stop-on-response", action="store_true",
                    help="stop as soon as the software-version response is decoded")
    dv.set_defaults(func=cmd_dlt_version)

    dc = sub.add_parser("dlt-capture", help="passively capture and summarize DLT logs")
    common(dc)
    dc.add_argument("--port", type=int, default=3490)
    dc.add_argument("--timeout", type=float, default=3.0)
    dc.add_argument("--seconds", type=float, default=20.0, help="0 = until Ctrl+C/disconnect")
    dc.set_defaults(func=cmd_dlt_capture)
    return p


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
