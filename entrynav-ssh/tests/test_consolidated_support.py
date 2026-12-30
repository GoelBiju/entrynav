#!/usr/bin/env python3
"""Offline tests for the consolidated CLI and its shared support code."""

from __future__ import annotations

import argparse
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import entrynav1_coding as coding  # noqa: E402
import entrynav1_coding_backup_restore as coding_cli  # noqa: E402
import entrynav1_finalize_ssh as finalize  # noqa: E402
import entrynav1_remote as remote  # noqa: E402
import entrynav1_ssh_unlock as unlock  # noqa: E402


class F15AParserTests(unittest.TestCase):
    def test_auto(self):
        self.assertEqual(unlock.parse_f15a_arg("auto"), "auto")

    def test_thirteen_hex_bytes(self):
        value = unlock.parse_f15a_arg("00 11 22 33 44 55 66 77 88 99 aa bb cc")
        self.assertEqual(len(value), 13)
        self.assertEqual(value.hex(), "00112233445566778899aabbcc")

    def test_invalid_values_are_rejected(self):
        for value in ("", "00" * 12, "00" * 14, "not-hex"):
            with self.assertRaises(argparse.ArgumentTypeError):
                unlock.parse_f15a_arg(value)


class RemotePasswordTests(unittest.TestCase):
    def test_environment_password_is_not_embedded(self):
        with mock.patch.dict(os.environ, {"ENTRYNAV_ROOT_PASSWORD": "test-only-password"}):
            self.assertEqual(remote.root_password(), "test-only-password")

    def test_password_file_takes_precedence(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "password"
            path.write_text("test-only-file-password\nsecond line\n", encoding="utf-8")
            self.assertEqual(remote.root_password(path), "test-only-file-password")

    def test_missing_noninteractive_password_fails_closed(self):
        env = dict(os.environ)
        for name in remote.PASSWORD_ENV:
            env.pop(name, None)
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(
            sys.stdin, "isatty", return_value=False
        ):
            with self.assertRaises(remote.RemoteError):
                remote.root_password()


class CliBuildTests(unittest.TestCase):
    def test_cli_builds_the_expected_image(self):
        stock_path = os.environ.get("ENTRYNAV1_STOCK_SWFL")
        if not stock_path:
            self.skipTest("set ENTRYNAV1_STOCK_SWFL to the stock swfl_00002465.bin.130_026_001 file")
        with tempfile.TemporaryDirectory() as td:
            output = pathlib.Path(td) / "patched.bin"
            rc = unlock.main(["build", stock_path, str(output)])
            self.assertEqual(rc, 0)
            self.assertEqual(output.stat().st_size, pathlib.Path(stock_path).stat().st_size)
            import hashlib
            self.assertEqual(
                hashlib.sha256(output.read_bytes()).hexdigest(),
                "a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5",
            )

    def test_online_flow_rejects_a_non_130_026_001_stock_swfl(self):
        with tempfile.TemporaryDirectory() as td:
            stock = pathlib.Path(td) / "swfl_00002465.bin.010_006_019"
            stock.write_bytes(b"not the target stock image")
            args = types.SimpleNamespace(stock_swfl=str(stock), work_dir=None)
            with self.assertRaises(unlock.EvfsPatchError):
                unlock.build_or_load_patched(args)


class CodingRestoreSafetyTests(unittest.TestCase):
    def test_password_is_acquired_before_the_first_coding_write(self):
        groups = {
            did: b"\x00" * length
            for did, length in {
                0x3000: 152, 0x3001: 151, 0x3002: 150, 0x3003: 150,
                0x3004: 150, 0x3005: 150,
            }.items()
        }
        args = types.SimpleNamespace(
            backup=str(pathlib.Path(tempfile.gettempdir()) / "not-a-real-backup.json"),
            dry_run=False,
            allow_vin_mismatch=False,
            gateway="192.0.2.1",
            local_ip="192.0.2.2",
            timeout=1.0,
            wait=1.0,
            password_file=None,
        )
        with mock.patch.object(coding, "key_status", return_value={"available": True}), \
                mock.patch.object(coding, "_load_keys_checked", return_value=(None, None)), \
                mock.patch.object(coding, "_load_backup", return_value=(groups, b"cps", "")), \
                mock.patch.object(coding_cli, "ncd_status", return_value=(True, 0)), \
                mock.patch.object(coding_cli, "read_target_vin", return_value=""), \
                mock.patch.object(coding_cli.remote, "root_password",
                                  side_effect=coding_cli.remote.RemoteError("missing test credential")) as password, \
                mock.patch.object(coding, "restore_backup") as restore:
            with self.assertRaises(coding_cli.remote.RemoteError):
                coding_cli.cmd_restore(args)
        password.assert_called_once_with(None)
        restore.assert_not_called()


class ToolImportTests(unittest.TestCase):
    def test_finalize_state_classification(self):
        self.assertEqual(
            finalize.classify(finalize.STOCK_SHA256, finalize.SWITCH_DEBUG), "final"
        )
        self.assertEqual(
            finalize.classify(finalize.PATCHED_SHA256, finalize.SWITCH_DEBUG),
            "bootstrap-patched-binary",
        )
        self.assertEqual(
            finalize.classify("00" * 32, finalize.SWITCH_DEBUG), "unknown-binary"
        )

    def test_validation_and_finalize_tools_import(self):
        self.assertTrue(hasattr(coding_cli, "cmd_backup"))
        self.assertTrue(hasattr(coding_cli, "cmd_restore"))
        self.assertTrue(hasattr(finalize, "read_state"))


if __name__ == "__main__":
    unittest.main()
