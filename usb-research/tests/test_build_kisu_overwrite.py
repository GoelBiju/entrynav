import io
import os
from pathlib import Path
import re
import sys
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_kisu_overwrite as builder


def _tar_headers(raw: bytes):
    """Read simple tar headers while obeying PAX/global header data blocks."""
    entries = []
    offset = 0
    while offset + 512 <= len(raw):
        block = raw[offset:offset + 512]
        if not any(block):
            break
        name = block[:100].split(b"\0", 1)[0].decode("ascii")
        typ = block[156:157].decode("ascii")
        linkname = block[157:257].split(b"\0", 1)[0].decode("ascii")
        size = int(block[124:136].split(b"\0", 1)[0].strip() or b"0", 8)
        if typ not in ("g", "x"):
            entries.append((name, typ, linkname, size, offset))
        offset += 512 + ((size + 511) // 512) * 512
    return entries


class KisuOverwriteBuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name) / "UPD99996.bin"

    def test_generates_expected_symlink_hardlink_pair(self):
        payload = b"unit-test-payload\x00\xff"
        builder.build_archive("/var/tmp/test-target", payload, self.output)
        raw = self.output.read_bytes()

        # A PAX global header must precede the simple entries.
        self.assertEqual(raw[257:262], b"ustar")
        self.assertEqual(raw[156:157], b"g")

        headers = _tar_headers(raw)
        names = [h[0] for h in headers]
        self.assertEqual(
            names,
            ["SWIP_00001E40_130_017_033.xml",
             "SWIP_00002450_130_017_034.xml",
             "SWUP_0000ABCD_130_017_034.bin"],
        )
        self.assertEqual([h[1] for h in headers], ["2", "1", "0"])
        self.assertEqual(headers[0][2], "/var/tmp/test-target")
        self.assertEqual(
            headers[1][2], "/tmp/kisu/SWIP_00001E40_130_017_033.xml"
        )
        self.assertEqual(headers[1][3], len(payload))

        data_at = headers[1][4] + 512
        self.assertEqual(raw[data_at:data_at + len(payload)], payload)

        # Both SWIP names must satisfy the agent's filename shape and use
        # different SWE IDs, so both survive per-ID selection.
        pattern = re.compile(
            r"^swip_[0-9a-f]{8}_[0-2][0-9]{2}_[0-2][0-9]{2}_[0-2][0-9]{2}\.xml$",
            re.IGNORECASE,
        )
        swips = [n for n in names if n.startswith("SWIP_")]
        self.assertTrue(all(pattern.fullmatch(n) for n in swips))
        self.assertNotEqual(swips[0][5:13].lower(), swips[1][5:13].lower())

    def test_rejects_relative_target(self):
        with self.assertRaises(ValueError):
            builder.build_archive("relative/path", b"x", self.output)

    def test_requires_upd_filename(self):
        with self.assertRaises(ValueError):
            builder.build_archive("/tmp/x", b"x", Path(self.tmp.name) / "bad.bin")

    def test_cli_reads_payload_file(self):
        payload_path = Path(self.tmp.name) / "payload.bin"
        payload_path.write_bytes(b"\x04\x86")
        rc = builder.main([
            "--target", "/var/opt/firewall/switch",
            "--payload", str(payload_path),
            "--output", str(self.output),
        ])
        self.assertEqual(rc, 0)
        headers = _tar_headers(self.output.read_bytes())
        self.assertEqual(headers[1][3], 2)
        data_at = headers[1][4] + 512
        self.assertEqual(
            self.output.read_bytes()[data_at:data_at + 2], b"\x04\x86"
        )

    def test_cli_reads_hex_payload(self):
        rc = builder.main([
            "--target", "/var/tmp/test-target",
            "--payload-hex", "0486",
            "--output", str(self.output),
        ])
        self.assertEqual(rc, 0)
        headers = _tar_headers(self.output.read_bytes())
        self.assertEqual(headers[1][3], 2)


if __name__ == "__main__":
    unittest.main()
