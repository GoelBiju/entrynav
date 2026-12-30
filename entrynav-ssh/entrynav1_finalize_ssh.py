#!/usr/bin/env python3
"""Finalize the EntryNav1 130.026.001 SSH bootstrap.

The temporary EVFS patch (check_debug_mode -> mov r0,#0; bx lr) is only used
to get the first root shell.  This script converts the unit to the stable
state on the reference car:

  1. write /var/opt/firewall/switch = 04 86 (big-endian 0x0486, debug value);
  2. restore the stock /bin/debug_mode_manager-3.9.0 byte-for-byte
     (SHA-256 85d94a...; owner root:udsdiag, mode 4750/setuid);
  3. reboot and verify root SSH, the switch bytes, the stock binary hash and
     `debug_mode_manager status` = debug.

Run --check-only first to see the unit's current state.  Nothing is changed
unless --yes-really-finalize is also passed.  This standalone path is useful
for resuming after an interrupted unlock and for read-only state checks; the
main unlock command already performs the same finalization automatically.

No credential is embedded.  Supply the root password through
ENTRYNAV_ROOT_PASSWORD, --password-file or an interactive prompt.  The stock
debug-manager binary must be extracted by the user from their own matching
firmware and supplied with --stock-binary.

Adapted from the second developer's 130.026.001 tooling with permission; see
README credits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import entrynav1_remote as remote

STOCK_SHA256 = "85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4"
PATCHED_SHA256 = "0ed3d47b0b122ec6f271d3d07132130d5f6bb914bc630bcd943b6fc14b33a8c0"
SWITCH_DEBUG = b"\x04\x86"
SWITCH_FIELD = b"\x02\x1d"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def classify(binary_sha: str, switch: bytes) -> str:
    if binary_sha == STOCK_SHA256 and switch == SWITCH_DEBUG:
        return "final"
    if binary_sha == PATCHED_SHA256 and switch == SWITCH_DEBUG:
        return "bootstrap-patched-binary"
    if binary_sha == STOCK_SHA256 and switch != SWITCH_DEBUG:
        return "stock-binary-switch-not-debug"
    if binary_sha == PATCHED_SHA256 and switch != SWITCH_DEBUG:
        return "bootstrap-patched-binary-switch-not-debug"
    return "unknown-binary"


def read_state(ssh) -> dict:
    code, out, err = remote.run(ssh, "id -u", timeout=15)
    if code != 0 or out.strip() != "0":
        raise RuntimeError("SSH root login failed: rc=%d out=%r err=%r" % (code, out[:100], err[:200]))
    binary = remote.download(ssh, "/bin/debug_mode_manager-3.9.0")
    try:
        switch = remote.download(ssh, "/var/opt/firewall/switch")
    except Exception:
        switch = b""
    code, status, _ = remote.run(ssh, "/bin/debug_mode_manager-3.9.0 status 2>&1", timeout=15)
    code2, ls, _ = remote.run(ssh, "ls -l /bin/debug_mode_manager-3.9.0; wc -c /bin/debug_mode_manager-3.9.0", timeout=15)
    return {
        "binary_sha256": sha256(binary),
        "binary_bytes": len(binary),
        "switch_hex": switch.hex(),
        "status": status.strip(),
        "ls": ls.strip(),
        "state": classify(sha256(binary), switch),
    }


def finalize(ssh, stock: bytes) -> None:
    print("writing debug switch 04 86")
    result = remote.run(ssh, "mkdir -p /var/opt/firewall; printf '\\004\\206' > /var/opt/firewall/switch; "
                            "chmod 644 /var/opt/firewall/switch; sync", timeout=20)
    if result[0] != 0:
        raise RuntimeError("switch write failed: %s" % (result[2] or result[1])[:300])
    got_switch = remote.download(ssh, "/var/opt/firewall/switch")
    if got_switch != SWITCH_DEBUG:
        raise RuntimeError("switch verification failed: %s" % got_switch.hex())
    print("switch: %s" % got_switch.hex())

    print("restoring stock debug_mode_manager-3.9.0")
    remote.upload(ssh, "/tmp/dm.orig", stock)
    result = remote.run(ssh, "cat /tmp/dm.orig > /bin/debug_mode_manager-3.9.0; "
                            "chown root:udsdiag /bin/debug_mode_manager-3.9.0; echo chown_rc=$?; "
                            "chmod 4750 /bin/debug_mode_manager-3.9.0; echo chmod_rc=$?; sync; "
                            "cmp -s /tmp/dm.orig /bin/debug_mode_manager-3.9.0; echo cmp_rc=$?; "
                            "ls -l /bin/debug_mode_manager-3.9.0", timeout=30)
    print(result[1].strip())
    if "cmp_rc=0" not in result[1] or "chown_rc=0" not in result[1] or "chmod_rc=0" not in result[1]:
        raise RuntimeError("binary restore verification failed")
    if "rwsr-x---" not in result[1] or "udsdiag" not in result[1]:
        raise RuntimeError("restored binary does not have the expected setuid root:udsdiag mode")
    got_binary = remote.download(ssh, "/bin/debug_mode_manager-3.9.0")
    if sha256(got_binary) != STOCK_SHA256:
        raise RuntimeError("downloaded binary hash %s != stock %s" % (sha256(got_binary), STOCK_SHA256))
    print("binary: %s (%d bytes)" % (sha256(got_binary), len(got_binary)))
    print("finalize pre-reboot checks OK")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gateway", required=True, help="ENET/HSFZ gateway IPv4")
    parser.add_argument("--local-ip", help="laptop ENET IPv4")
    parser.add_argument("--hu-ip", help="current HU IP, skip the boot/SSH wait")
    parser.add_argument("--stock-binary", type=Path, required=True,
                        help="stock debug_mode_manager-3.9.0 extracted from your own SWFL")
    parser.add_argument("--password-file", help="file whose first line is the root password")
    parser.add_argument("--hostkey", help="optional pinned SSH SHA256 host-key fingerprint")
    parser.add_argument("--plink", help="path to PuTTY plink")
    parser.add_argument("--pscp", help="path to PuTTY pscp")
    parser.add_argument("--tester-address", default="F4", help="HSFZ tester address (default F4)")
    parser.add_argument("--wait", type=float, default=300.0, help="seconds to wait for SSH")
    parser.add_argument("--check-only", action="store_true", help="read state only")
    parser.add_argument("--yes-really-finalize", action="store_true", help="write switch and restore stock binary")
    parser.add_argument("--reboot", action="store_true", help="reboot after finalize and verify again")
    parser.add_argument("--evidence", type=Path, help="write a JSON evidence file here")
    args = parser.parse_args(argv)

    if not args.stock_binary.is_file():
        raise SystemExit("stock binary not found: %s" % args.stock_binary)
    stock = args.stock_binary.read_bytes()
    if sha256(stock) != STOCK_SHA256 or len(stock) != 29052:
        raise SystemExit("stock binary is not the expected 3.9.0 build: %s (%d bytes)" % (
            sha256(stock), len(stock)))
    if not args.check_only and not args.yes_really_finalize:
        raise SystemExit("refusing to write without --yes-really-finalize; run --check-only first")
    password = remote.root_password(args.password_file)
    tester = int(args.tester_address, 16)

    ip = args.hu_ip or remote.wait_for_ssh(args.gateway, args.local_ip, timeout=args.wait,
                                            tester=tester, log=print)
    print("HU:", ip)
    ssh = remote.make_ssh(ip, password, hostkey=args.hostkey, plink=args.plink,
                          pscp=args.pscp, log=print)
    state = read_state(ssh)
    print(json.dumps(state, indent=2))
    if args.check_only:
        return 0
    if state["state"] == "final":
        print("already in the final state; nothing to write")
        return 0

    finalize(ssh, stock)

    if args.reboot:
        print("rebooting")
        try:
            remote.run(ssh, "sync; reboot", timeout=10)
        except Exception as exc:  # noqa: BLE001 - connection drops on reboot
            print("reboot command:", type(exc).__name__)
        time.sleep(15)
        ip2 = remote.wait_for_ssh(args.gateway, args.local_ip, timeout=args.wait,
                                   tester=tester, log=print)
        print("HU after reboot:", ip2)
        ssh2 = remote.make_ssh(ip2, password, hostkey=ssh.hostkey, plink=args.plink,
                               pscp=args.pscp, log=print)
        state2 = read_state(ssh2)
        print(json.dumps(state2, indent=2))
        if state2["state"] != "final":
            raise SystemExit("post-reboot state is %s, not final" % state2["state"])
        if state2["status"] and "debug" not in state2["status"]:
            raise SystemExit("post-reboot status did not report debug: %r" % state2["status"])
        state = state2

    if args.evidence:
        data = {
            "time": datetime.now(timezone.utc).isoformat(),
            "hu_ip": ip,
            "state": state,
        }
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        args.evidence.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print("evidence:", args.evidence)
    print("FINALIZE DONE")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print("error:", type(exc).__name__, exc, file=sys.stderr)
        raise SystemExit(1)
