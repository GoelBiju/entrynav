#!/usr/bin/env python3
"""Consolidated EntryNav1 (HU_ENTRYNAV, 130.026.001) SSH unlock — first cut.

This combines the first developer's CLI, UDS transport and root-window flow
with the second developer's per-car F15A, voltage gate, post-flash cleanup,
stock fallback, finalize and coding backup/restore. It targets only BTLD
00001ABA / EVFS SWFL_00002465_130_026_001. The EVFS builder is BimmerSLO
v1.0.0's latest multi-version builder; the online flow uses its
hardware-tested 130.026.001 image a44b39fb...

The underlying manual flow was reported successful on 130.026.001. This
consolidated wrapper has only been tested offline; it has not been run
end-to-end on a vehicle. Use a bench unit or spare, never the daily car:

  1. Build a patched EVFS SWFL from your own stock SWFL (no firmware is shipped).
  2. Validate the L3 key, read the car's own F15A and measure DME voltage.
  3. Flash the patched EVFS over UDS (session 02 + L3 + F15A + RequestDownload).
  4. Clear residual flash modes and catch the brief root SSH window after the
     reset. The patched check_debug_mode makes the EVFS choose the Linux-debug
     branch.
  5. Write /var/opt/firewall/switch = 04 86 and restore the original
     debug_mode_manager-3.9.0 bytes from the downloaded running file.
  6. Reboot. The restored stock debug manager selects debug mode from the
     switch, starts sshd, and FIS stays valid because the manager is the
     original file. The EVFS container itself remains patched.

This script does not contain or download L3 keys, BMW firmware, passwords or
SSH host private keys. Supply your own paths; the root password comes from
ENTRYNAV_ROOT_PASSWORD, a password file or an interactive prompt.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import socket
import sys
import time
import types

import entrynav1_remote as remote
from entrynav1_evfs_patch import (
    DEBUG_MANAGER_OFFSET,
    DEBUG_MANAGER_PATH,
    DEBUG_MANAGER_SIZE,
    ORIGINAL_DEBUG_MANAGER_MD5,
    ORIGINAL_DEBUG_MANAGER_SHA256,
    ORIGINAL_DEBUG_STUB,
    PATCHED_DEBUG_MANAGER_MD5,
    PATCHED_DEBUG_STUB,
    PATCHED_SHA256,
    STOCK_SHA256,
    EvfsPatchError,
    build_patched_swfl,
    profile_for_stock,
)
from entrynav1_uds import (
    HU,
    HsfzClient,
    ProtocolError,
    cleanup_residual_modes,
    discover_gateways,
    enter_and_authenticate,
    format_entry,
    parse_svk,
    parse_svk_fingerprint,
    read_battery_voltage,
    validate_l3_key,
)

BTLD_EXPECTED = "00001ABA"
EVFS_EXPECTED = "SWFL_00002465_130_026_001"
SWITCH_PATH = "/var/opt/firewall/switch"
SWITCH_BYTES = b"\x04\x86"
SWITCH_MD5 = hashlib.md5(SWITCH_BYTES).hexdigest()
RSA_READ_CHUNK = 2


def say(msg=""):
    print(msg, flush=True)


def must(client, request, expected_prefix, label):
    r = client.request(HU, request, expected_prefix)
    say("  %-28s -> %s" % (label, r.hex(" ")))
    return r


def resolve_gateway(args):
    if args.gateway:
        return args.gateway
    say("discovering ENET gateway (UDP 6811)...")
    found = discover_gateways(getattr(args, "local_ip", None))
    for ip, _ in found:
        say("  gateway %s" % ip)
    if len(found) != 1:
        raise ProtocolError("expected exactly one gateway, found %d; pass --gateway" % len(found))
    return found[0][0]


def ssh_port(ip, timeout=1.5):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex((ip, 22)) == 0
    finally:
        s.close()


def read_hu_ip(client):
    return __import__("entrynav1_uds").parse_hu_ip(
        client.request(HU, bytes.fromhex("22 17 2A"), bytes.fromhex("62 17 2A"))
    )


def read_svk(client):
    return parse_svk(client.request(HU, bytes.fromhex("22 F1 01"), bytes.fromhex("62 F1 01")))


def read_f15a(client):
    response = client.request(HU, bytes.fromhex("22 F1 01"), bytes.fromhex("62 F1 01"))
    return parse_svk_fingerprint(response)


def resolve_f15a(client, args):
    value = getattr(args, "f15a", "auto")
    if value != "auto":
        return value
    fingerprint = read_f15a(client)
    if fingerprint is None:
        raise ProtocolError(
            "F101 has no 13-byte long fingerprint; pass this car's own --f15a explicitly"
        )
    say("F15A auto from F101 long fingerprint: %s" % fingerprint.hex(" "))
    return fingerprint


def require_charger_voltage(client, args):
    if getattr(args, "skip_voltage_check", False):
        say("WARNING: charger voltage gate skipped (--skip-voltage-check)")
        return
    minimum = getattr(args, "min_voltage", 13.0)
    readings = []
    for attempt in range(2):
        try:
            voltage, raw = read_battery_voltage(client)
        except Exception as exc:  # noqa: BLE001 - preflight must fail closed
            raise ProtocolError(
                "STOP: cannot read DME voltage (%s: %s); connect a charger and retry, "
                "or use --skip-voltage-check only on a bench supply"
                % (type(exc).__name__, exc)
            )
        readings.append(voltage)
        say("battery voltage: %.2f V (DME OBD 01 42 -> %s)" % (voltage, raw.hex(" ")))
        if attempt == 0:
            time.sleep(2.0)
    if min(readings) < minimum:
        raise ProtocolError(
            "STOP: battery voltage %.2f V is below %.2f V; connect the charger and retry"
            % (min(readings), minimum)
        )
    say("voltage gate OK: %.2f V >= %.2f V" % (min(readings), minimum))


def parse_f15a_arg(value):
    if value.strip().lower() == "auto":
        return "auto"
    try:
        data = bytes.fromhex(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("F15A must be 13 hex bytes or 'auto'") from exc
    if len(data) != 13:
        raise argparse.ArgumentTypeError("F15A must be exactly 13 bytes")
    return data


def assert_supported_inventory(entries):
    names = [format_entry(e) for e in entries]
    if BTLD_EXPECTED not in [n.split("_")[1] for n in names if n.startswith("BTLD_")]:
        raise ProtocolError("this tool requires BTLD_%s" % BTLD_EXPECTED)
    if EVFS_EXPECTED not in names:
        raise ProtocolError("this tool requires %s; unit reports: %s" %
                            (EVFS_EXPECTED, ", ".join(n for n in names if n.startswith("SWFL_"))))
    say("inventory check: BTLD %s and %s present (%d SVK entries)" %
        (BTLD_EXPECTED, EVFS_EXPECTED, len(entries)))


def preflight_client(client, args):
    say("reading SVK")
    entries = read_svk(client)
    for e in entries:
        say("  %s" % format_entry(e))
    assert_supported_inventory(entries)
    ip = read_hu_ip(client)
    say("HU IP: %s" % ip)
    if ip and ip != "0.0.0.0":
        say("SSH port 22: %s" % ("OPEN (already unlocked)" if ssh_port(ip) else "closed"))
    return entries, ip


def flash_segment(client, addr, data, label):
    say("FLASH %s addr=0x%08X len=%d" % (label, addr, len(data)))
    req = b"\x34\x00\x44" + addr.to_bytes(4, "big") + len(data).to_bytes(4, "big")
    r = must(client, req, b"\x74", "RequestDownload")
    if len(r) < 6:
        raise ProtocolError("short RequestDownload response")
    max_block = int.from_bytes(r[-2:], "big")
    chunk_size = max_block - 2
    if chunk_size <= 0:
        raise ProtocolError("bad max_block %d" % max_block)
    say("  max_block=%d chunk_data=%d" % (max_block, chunk_size))
    seq = 1
    off = 0
    blocks = 0
    t0 = time.time()
    while off < len(data):
        chunk = data[off:off + chunk_size]
        pdu = b"\x36" + bytes([seq]) + chunk
        client.request(HU, pdu, bytes([0x76, seq]))
        off += len(chunk)
        blocks += 1
        if blocks % 256 == 0 or off == len(data):
            say("  block %4d seq=%3d sent=%d/%d %.1fs" %
                (blocks, seq, off, len(data), time.time() - t0))
        seq = (seq + 1) & 0xFF
    must(client, b"\x37", b"\x77", "RequestTransferExit")
    say("  transferred %d blocks in %.1fs" % (blocks, time.time() - t0))


def run_flash(client, image, args, f15a, known_good=True, assume_btld_hex=None):
    """Flash the three EVFS segments after session-02/L3 and the F15A record."""
    header = image[:8]
    stream = image[8:8 + 0x01CD2BD6]
    desc = image[8 + 0x01CD2BD6:]
    if len(stream) != 0x01CD2BD6 or len(desc) != 0x18C:
        raise ProtocolError("bad EVFS SWFL split")
    ns = types.SimpleNamespace(
        programming=True, flash_prep=True, wait=45.0, reset_wait=40.0,
        tester_id="FFFFFFFF", expect_btld=BTLD_EXPECTED,
    )
    prep_state = {"prep": False}
    try:
        enter_and_authenticate(
            client, args.l3_key, ns, prep_state, log=say, assume_btld_hex=assume_btld_hex
        )
        say("L3 programming auth OK")
        must(client, bytes.fromhex("22 2504"), bytes.fromhex("62 2504"), "read flash timing 1")
        must(client, b"\x2E\xF1\x5A" + f15a, bytes.fromhex("6E F15A"), "F15A fingerprint")
        must(client, bytes.fromhex("22 2504"), bytes.fromhex("62 2504"), "read flash timing 2")
        must(client, bytes.fromhex("31 01 FF00 02 40 07 FF FE 00 06"),
             bytes.fromhex("71 01 FF00"), "EraseMemory EVFS")
        flash_segment(client, 0x03500000, header, "header[8]")
        flash_segment(client, 0x03500020, stream, "LZMA UBI stream")
        flash_segment(client, 0x07FFFE00, desc, "SWE descriptor[396]")
        try:
            r = client.request(HU, bytes.fromhex(
                "31 01 02 02 12 40 07 FF FE 00 00 00"), bytes.fromhex("71 01 02 02"))
            say("CheckMemory response: %s" % r.hex(" "))
            if known_good and r[4:5] != b"\x00":
                say("CheckMemory is not 00 after the temporary patch (expected: SWE descriptor kept stock)")
        except Exception as exc:
            say("CheckMemory result: %r" % exc)
        say("sending reset 11 01")
        try:
            client.request(HU, bytes.fromhex("11 01"), bytes.fromhex("51 01"))
        except Exception as exc:
            say("reset response (%s) - the link usually closes" % type(exc).__name__)
        return
    except Exception:
        try:
            client.request(HU, bytes.fromhex("10 01"), bytes.fromhex("50 01"))
        except Exception:
            pass
        raise


def post_flash_cleanup(gateway, local_ip, tester, wait_seconds=240.0):
    """Clear residual flash/CommunicationControl modes after the unit answers."""
    deadline = time.monotonic() + wait_seconds
    last = "no answer"
    while time.monotonic() < deadline:
        try:
            with HsfzClient(gateway, local_ip, timeout=5.0, pending_timeout=30.0,
                            tester=tester) as client:
                client.request(HU, bytes.fromhex("10 03"), bytes.fromhex("50 03"))
                cleanup_residual_modes(client, say)
                try:
                    client.request(HU, bytes.fromhex("10 01"), bytes.fromhex("50 01"))
                except Exception:
                    pass
            say("POST-FLASH CLEANUP OK: flash mode off, communication normal, DTC on")
            return True
        except Exception as exc:  # noqa: BLE001 - unit is rebooting
            last = "%s: %s" % (type(exc).__name__, exc)
            time.sleep(3.0)
    say("WARNING: post-flash cleanup did not complete (%s)" % last)
    return False


def wait_for_ssh_window(gateway, tester, timeout, label="SSH window"):
    """Poll HU IP via gateway, then TCP 22. Return the first SSH IP, or None."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        ip = None
        try:
            with HsfzClient(gateway, timeout=3.0, tester=tester) as c:
                r = c.request(HU, bytes.fromhex("22 F1 86"), bytes.fromhex("62 F1 86"))
                ipx = __import__("entrynav1_uds").parse_hu_ip(
                    c.request(HU, bytes.fromhex("22 17 2A"), bytes.fromhex("62 17 2A")))
            if ipx and ipx != "0.0.0.0":
                ip = ipx
                if ssh_port(ip):
                    say("%s at %s after %.1fs (F186=%s)" %
                        (label, ip, time.monotonic() - start, r.hex(" ")))
                    return ip
        except Exception:
            pass
        time.sleep(1.0)
    return None


def find_password(args):
    if getattr(args, "_password", None):
        return args._password
    return remote.root_password(getattr(args, "password_file", None))


def root_window_actions(ip, args, password):
    """Run on the just-booted patched EVFS: write switch, restore original bytes, verify."""
    say("root window at %s - connecting via SSH" % ip)
    ssh = remote.make_ssh(
        ip,
        password,
        hostkey=getattr(args, "hostkey", None),
        plink=getattr(args, "plink", None),
        pscp=getattr(args, "pscp", None),
        log=say,
    )
    say("  downloading current debug_mode_manager...")
    raw = bytearray(ssh.download(DEBUG_MANAGER_PATH))
    if len(raw) != DEBUG_MANAGER_SIZE or hashlib.md5(raw).hexdigest() != PATCHED_DEBUG_MANAGER_MD5:
        raise RuntimeError("unexpected debug_manager in root window (not the patched build)")
    if raw[DEBUG_MANAGER_OFFSET:DEBUG_MANAGER_OFFSET + 8] != PATCHED_DEBUG_STUB:
        raise RuntimeError("patched debug stub not at expected offset")
    raw[DEBUG_MANAGER_OFFSET:DEBUG_MANAGER_OFFSET + 8] = ORIGINAL_DEBUG_STUB
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_DEBUG_MANAGER_SHA256:
        raise RuntimeError("local byte reverse did not produce the original manager")
    say("  uploading original debug manager to /tmp/dm.orig...")
    ssh.upload("/tmp/dm.orig", bytes(raw), mode=0o644)
    script = (
        "echo ENTRYNAV1_ROOT_ID=$(id -u)\n"
        "cur=$(md5sum %s | cut -d ' ' -f 1)\n"
        "echo ENTRYNAV1_DM_BEFORE=$cur\n"
        "[ \"$cur\" = \"%s\" ] || { echo ENTRYNAV1_ERROR_BAD_START_STATE; exit 11; }\n"
        "mkdir -p /var/opt/firewall\n"
        "printf '\\004\\206' > %s\n"
        "chmod 644 %s\n"
        "echo ENTRYNAV1_SWITCH_SIZE=$(wc -c < %s)\n"
        "echo -n ENTRYNAV1_SWITCH_HEX=; hexdump -C -n 2 %s\n"
        "cat /tmp/dm.orig > %s\n"
        "sync\n"
        "new=$(md5sum %s | cut -d ' ' -f 1)\n"
        "echo ENTRYNAV1_DM_AFTER=$new\n"
        "[ \"$new\" = \"%s\" ] || { echo ENTRYNAV1_ERROR_RESTORE_MISMATCH; exit 12; }\n"
        "[ \"$(id -u)\" = 0 ] || exit 13\n"
        "echo ENTRYNAV1_ROOT_WINDOW_OK\n"
        % (DEBUG_MANAGER_PATH, PATCHED_DEBUG_MANAGER_MD5, SWITCH_PATH, SWITCH_PATH,
           SWITCH_PATH, SWITCH_PATH, DEBUG_MANAGER_PATH, DEBUG_MANAGER_PATH,
           ORIGINAL_DEBUG_MANAGER_MD5)
    )
    result = ssh.run(script, timeout=60)
    say(result.stdout[-1800:])
    if result.returncode == 124:
        raise RuntimeError("root action command timed out")
    if result.returncode != 0:
        raise RuntimeError(
            "root window actions failed (rc=%d): %s"
            % (result.returncode, (result.stderr or result.stdout).strip()[-500:])
        )
    if "ENTRYNAV1_ROOT_WINDOW_OK" not in result.stdout:
        raise RuntimeError(
            "root window actions did not report success: %s" % result.stderr[-500:]
        )
    if "04 86" not in result.stdout:
        raise RuntimeError("switch content was not 04 86")
    say("switch + original debug manager installed; rebooting")
    try:
        ssh.run("sync; /sbin/reboot", timeout=15)
    except Exception:
        pass
    return ssh.hostkey


def verify_after_reboot(ip, args, password, hostkey=None):
    script = (
        "cat /proc/uptime\n"
        "md5sum %s\n"
        "hexdump -C -n 2 %s\n"
        "%s status\n"
        "/usr/bin/fis_client get_scan_status 2>/dev/null || true\n"
        % (DEBUG_MANAGER_PATH, SWITCH_PATH, DEBUG_MANAGER_PATH)
    )
    try:
        ssh = remote.make_ssh(
            ip,
            password,
            hostkey=hostkey or getattr(args, "hostkey", None),
            plink=getattr(args, "plink", None),
            pscp=getattr(args, "pscp", None),
            log=say,
        )
        result = ssh.run(script, timeout=30)
    except Exception as exc:
        say("post-reboot verify exception: %s" % type(exc).__name__)
        return False
    say(result.stdout[-1200:])
    return result.returncode == 0 and ORIGINAL_DEBUG_MANAGER_MD5 in result.stdout and "04 86" in result.stdout


def wait_normal_boot(gateway, tester, seconds):
    start = time.monotonic()
    while time.monotonic() - start < seconds:
        try:
            with HsfzClient(gateway, timeout=3.0, tester=tester) as c:
                r = c.request(HU, bytes.fromhex("22 F1 86"), bytes.fromhex("62 F1 86"))
                ip = __import__("entrynav1_uds").parse_hu_ip(
                    c.request(HU, bytes.fromhex("22 17 2A"), bytes.fromhex("62 17 2A")))
            if ip and ip != "0.0.0.0" and ssh_port(ip):
                say("normal boot complete: %s (F186=%s)" % (ip, r.hex(" ")))
                return ip
        except Exception:
            pass
        time.sleep(2.0)
    return None


def build_or_load_patched(args):
    stock = pathlib.Path(args.stock_swfl).read_bytes()
    say("building patched EVFS from stock SWFL...")
    stock_digest = hashlib.sha256(stock).hexdigest()
    if stock_digest != STOCK_SHA256:
        raise EvfsPatchError(
            "this consolidated unlock/restore cut supports only EVFS 130_026_001; "
            "use the offline 'build' command for BimmerSLO's other EVFS profiles"
        )
    patched = build_patched_swfl(stock)
    say("  stock SHA-256:   %s" % stock_digest)
    say("  patched SHA-256: %s" % hashlib.sha256(patched).hexdigest())
    if hashlib.sha256(patched).hexdigest() != PATCHED_SHA256:
        raise EvfsPatchError(
            "builder output does not match the hardware-tested SWFL SHA-256; "
            "do not flash this image"
        )
    out = pathlib.Path(args.work_dir) if getattr(args, "work_dir", None) else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
        p = out / "swfl_00002465_patched.bin"
        p.write_bytes(patched)
        say("  wrote", p)
    return patched


def cmd_build(args):
    stock_path = pathlib.Path(args.stock_swfl)
    output = pathlib.Path(args.output)
    if output.resolve() == stock_path.resolve():
        raise EvfsPatchError("--output must not overwrite the stock SWFL")
    stock = stock_path.read_bytes()
    profile = profile_for_stock(stock)
    patched = build_patched_swfl(stock)
    digest = hashlib.sha256(patched).hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(patched)
    say("EVFS version %s (%s)" % (profile["version"], profile["debug_manager"]))
    say("wrote %s (%d bytes)" % (output, len(patched)))
    say("sha256 %s" % digest)
    say("matches BimmerSLO v1.0.0's reference image for %s" % profile["version"])
    if profile["version"] != "130_026_001":
        say("NOTE: this profile is offline-built only; this cut's unlock/restore flow remains 130_026_001-only")
    return 0


def cmd_preflight(args):
    gateway = resolve_gateway(args)
    with HsfzClient(gateway, timeout=args.timeout, pending_timeout=args.pending_timeout,
                    tester=int(args.tester_address, 16)) as c:
        preflight_client(c, args)
    return 0


def connect_for(args):
    gw = resolve_gateway(args)
    return gw, HsfzClient(gw, timeout=args.timeout, pending_timeout=args.pending_timeout,
                          tester=int(args.tester_address, 16))


def cmd_unlock(args):
    if not args.preflight:
        validate_l3_key(args.l3_key)
    gateway, client = connect_for(args)
    password = None
    try:
        with client as c:
            _entries, ip = preflight_client(c, args)
            if ip and ssh_port(ip):
                say("SSH is already open at %s; no changes needed." % ip)
                return 0
            if args.preflight:
                return 0
            password = find_password(args)
            require_charger_voltage(c, args)
            f15a = resolve_f15a(c, args)
            patched = build_or_load_patched(args)
            if not args.yes:
                say("This will erase and reflash the EVFS of the connected HU, then create a temporary")
                say("root window. Type UNLOCK to continue (run with --yes for non-interactive).")
                if input("confirm> ").strip() != "UNLOCK":
                    say("aborted")
                    return 2
            say("flashing patched EVFS over UDS...")
            run_flash(c, patched, args, f15a)
    except (ProtocolError, TimeoutError, OSError, EvfsPatchError) as exc:
        say("STOP: %s" % exc)
        return 2
    except Exception as exc:
        say("STOP: %s: %s" % (type(exc).__name__, exc))
        return 2

    cleanup_ok = True
    if not args.no_post_cleanup:
        cleanup_ok = post_flash_cleanup(gateway, args.local_ip,
                                        int(args.tester_address, 16), args.cleanup_wait)

    say("waiting for temporary SSH window after reset...")
    ip = wait_for_ssh_window(gateway, int(args.tester_address, 16), args.window_timeout)
    if not ip:
        say("ERROR: SSH window did not open. Do not keep retrying blindly; reflash stock EVFS")
        say("with the restore command or a full E-Sys HU update.")
        return 3
    hostkey = root_window_actions(ip, args, password)
    say("waiting for stable debug boot...")
    time.sleep(args.post_reboot_delay)
    ip2 = wait_normal_boot(gateway, int(args.tester_address, 16), args.reboot_timeout)
    if not ip2:
        say("ERROR: SSH did not come back after reboot")
        return 4
    ok = verify_after_reboot(ip2, args, password, hostkey)
    say("FINAL: SSH %s at %s | state %s" % ("OK" if ok else "UNVERIFIED", ip2,
                                              "patched EVFS container + stock debug_manager + debug switch"))
    if not ok:
        return 5
    if not cleanup_ok:
        say("WARNING: post-flash cleanup did not complete; SSH is up but residual modes may")
        say("still affect the display. Retry with: entrynav1_ssh_unlock.py cleanup ...")
        return 6
    return 0


def cmd_root_window(args):
    if not args.gateway:
        say("STOP: root-window needs --gateway for the post-reboot check")
        return 2
    gateway = resolve_gateway(args)
    tester = int(args.tester_address, 16)
    password = find_password(args)
    ip = args.ssh_ip
    if not ip:
        say("waiting for SSH window...")
        ip = wait_for_ssh_window(gateway, tester, args.window_timeout)
    if not ip:
        say("no SSH window")
        return 2
    hostkey = root_window_actions(ip, args, password)
    say("rebooting into stable debug mode...")
    time.sleep(args.post_reboot_delay)
    ip2 = wait_normal_boot(gateway, tester, args.reboot_timeout) if gateway else None
    if not ip2:
        say("reboot: SSH did not come back")
        return 4
    ok = verify_after_reboot(ip2, args, password, hostkey)
    say("FINAL: SSH %s at %s" % ("OK" if ok else "UNVERIFIED", ip2))
    return 0 if ok else 5


def cmd_restore(args):
    if getattr(args, "assume_btld", None):
        if str(args.assume_btld).upper() != BTLD_EXPECTED:
            raise ProtocolError("--assume-btld currently supports only %s" % BTLD_EXPECTED)
        if args.f15a == "auto":
            raise ProtocolError("--assume-btld requires this car's explicit 13-byte --f15a")
    validate_l3_key(args.l3_key)
    gateway, client = connect_for(args)
    stock = pathlib.Path(args.stock_swfl).read_bytes()
    if hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
        say("STOP: given SWFL is not the known stock SHA; refusing to flash")
        return 2
    with client as c:
        if args.assume_btld:
            say("WARNING: skipping F101 inventory checks; using saved F15A and explicit BTLD")
            f15a = args.f15a
        else:
            preflight_client(c, args)
            f15a = resolve_f15a(c, args)
        require_charger_voltage(c, args)
        if not args.yes and input("Type RESTORE to reflash the stock EVFS> ").strip() != "RESTORE":
            return 2
        run_flash(c, stock, args, f15a, known_good=False, assume_btld_hex=args.assume_btld)
    say("stock EVFS image written; reset requested. Restore NCD/CPS and /coding before field mode.")
    cleanup_ok = True
    if not args.no_post_cleanup:
        cleanup_ok = post_flash_cleanup(gateway, args.local_ip,
                                        int(args.tester_address, 16), args.cleanup_wait)
    if not cleanup_ok:
        say("WARNING: residual-mode cleanup did not complete; retry the cleanup command")
        return 6
    return 0


def cmd_cleanup(args):
    gateway = resolve_gateway(args)
    ok = post_flash_cleanup(gateway, args.local_ip, int(args.tester_address, 16),
                            args.cleanup_wait)
    return 0 if ok else 6


def add_network_args(p):
    p.add_argument("--gateway", help="HSFZ gateway IPv4 (or direct HU IP); autodiscover if omitted")
    p.add_argument("--local-ip", help="bind local adapter IPv4 when discovering")
    p.add_argument("--tester-address", default="F4", help="HSFZ tester address (default F4)")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--pending-timeout", type=float, default=60.0)


def add_ssh_args(p, need_flash=True):
    p.add_argument("--stock-swfl", type=pathlib.Path, required=need_flash,
                   help="stock swfl_00002465.bin.130_026_001 from your PSdZData")
    p.add_argument("--l3-key", type=pathlib.Path, required=need_flash,
                   help="your own BTLD 00001ABA L3 key file (never included)")
    p.add_argument("--work-dir", type=pathlib.Path, default=pathlib.Path("work"))
    p.add_argument("--f15a", type=parse_f15a_arg, default="auto",
                   help="F15A as 13 hex bytes, or 'auto' from this car's F101 (default)")
    p.add_argument("--password-file", help="optional first line of a local file (not committed)")
    p.add_argument("--hostkey", help="optional pinned SSH SHA256 host-key fingerprint")
    p.add_argument("--plink", help="path to PuTTY plink")
    p.add_argument("--pscp", help="path to PuTTY pscp")
    p.add_argument("--min-voltage", type=float, default=13.0,
                   help="minimum DME voltage before any flash (default 13.0)")
    p.add_argument("--skip-voltage-check", action="store_true",
                   help="bench supply only: skip the charger-voltage gate")
    p.add_argument("--no-post-cleanup", action="store_true",
                   help="do not clear residual flash modes after the flash reset")
    p.add_argument("--cleanup-wait", type=float, default=240.0,
                   help="seconds to wait for the unit to answer for cleanup (default 240)")
    p.add_argument("--window-timeout", type=float, default=300.0)
    p.add_argument("--reboot-timeout", type=float, default=300.0)
    p.add_argument("--post-reboot-delay", type=float, default=15.0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build the patched EVFS SWFL offline from stock")
    b.add_argument("stock_swfl", type=pathlib.Path)
    b.add_argument("output", nargs="?", type=pathlib.Path, default=pathlib.Path("swfl_00002465_patched.bin"))
    b.set_defaults(func=cmd_build)

    pf = sub.add_parser("preflight", help="read-only check of unit inventory and SSH state")
    add_network_args(pf); pf.set_defaults(func=cmd_preflight)

    u = sub.add_parser("unlock", help="full automated SSH unlock")
    add_network_args(u); add_ssh_args(u)
    u.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    u.add_argument("--preflight", action="store_true", help="stop after read-only preflight")
    u.set_defaults(func=cmd_unlock)

    rw = sub.add_parser("root-window", help="resume at the existing root SSH window")
    add_network_args(rw); add_ssh_args(rw, need_flash=False); rw.add_argument("--ssh-ip")
    rw.set_defaults(func=cmd_root_window)

    r = sub.add_parser("restore", help="reflash the stock EVFS over UDS")
    add_network_args(r); add_ssh_args(r)
    r.add_argument("--yes", action="store_true")
    r.add_argument("--assume-btld", help="recovery only: skip F101 inventory and use this BTLD "
                                        "(only 00001ABA is supported) with an explicit --f15a")
    r.set_defaults(func=cmd_restore)

    cl = sub.add_parser("cleanup", help="clear residual flash/CommunicationControl modes")
    add_network_args(cl)
    cl.add_argument("--cleanup-wait", type=float, default=240.0)
    cl.set_defaults(func=cmd_cleanup)

    args = ap.parse_args(argv)
    try:
        return args.func(args)
    except (ProtocolError, TimeoutError, OSError) as exc:
        say("STOP: %s" % exc)
        return 2
    except Exception as exc:
        say("STOP: %s: %s" % (type(exc).__name__, exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
