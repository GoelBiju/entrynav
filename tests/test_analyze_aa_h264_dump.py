#!/usr/bin/env python3
"""Offline tests for tools/analyze_aa_h264_dump.py (no car or phone needed)."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "analyze_aa_h264_dump.py"
SPEC = importlib.util.spec_from_file_location("analyze_aa_h264_dump", TOOL)
analyzer = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(analyzer)


# SPS/PPS generated locally with FFmpeg 8.0.1 / libx264, 320x240, 30 fps.
# Keeping only parameter sets makes the fixtures small and reviewable.
FIXTURES = {
    "baseline": (
        "6742c00dd90141fb0110000003001000000303c0f142a480",
        "68cb83cb20",
    ),
    "main_cavlc": (
        "674d400dd90141fb0110000003001000000303c0f142a480",
        "68cbc3cb20",
    ),
    "high_cabac_8x8": (
        "6764000dacb20283f60220000003002000000781e28549",
        "68ebc3cb22c0",
    ),
    # Parameter sets from the real Samsung SM-S928B Android Auto session
    # captured in IDEmu on 2027-01-02 (AA 18.2.664664-release, Android 17).
    "real_aa_20270102": (
        "6742801fda0320f69a8080808368509a80",
        "68ce06f2",
    ),
}


def annex_b(*hex_units: str) -> bytes:
    return b"".join(b"\x00\x00\x00\x01" + bytes.fromhex(unit) for unit in hex_units)


class ParameterSetParseTests(unittest.TestCase):
    def test_baseline_is_cavlc_without_8x8(self) -> None:
        sps_hex, pps_hex = FIXTURES["baseline"]
        sps = analyzer.parse_sps(bytes.fromhex(sps_hex))
        pps = analyzer.parse_pps(bytes.fromhex(pps_hex))
        self.assertEqual(sps["profile"], "Constrained Baseline")
        self.assertEqual(sps["profile_idc"], 66)
        self.assertEqual((sps["width"], sps["height"]), (320, 240))
        self.assertEqual((sps["level_idc"], sps["level"]), (13, "1.3"))
        self.assertEqual(sps["fps"], 30.0)
        self.assertEqual(pps["entropy_coding"], "CAVLC")
        self.assertFalse(pps["transform_8x8_mode_flag"])

    def test_main_cavlc_is_parsed(self) -> None:
        sps_hex, pps_hex = FIXTURES["main_cavlc"]
        sps = analyzer.parse_sps(bytes.fromhex(sps_hex))
        pps = analyzer.parse_pps(bytes.fromhex(pps_hex))
        self.assertEqual(sps["profile"], "Main")
        self.assertEqual(sps["profile_idc"], 77)
        self.assertEqual(pps["entropy_coding"], "CAVLC")
        self.assertFalse(pps["transform_8x8_mode_flag"])

    def test_high_uses_cabac_and_8x8(self) -> None:
        sps_hex, pps_hex = FIXTURES["high_cabac_8x8"]
        sps = analyzer.parse_sps(bytes.fromhex(sps_hex))
        pps = analyzer.parse_pps(bytes.fromhex(pps_hex))
        self.assertEqual(sps["profile"], "High")
        self.assertEqual(sps["profile_idc"], 100)
        self.assertEqual(pps["entropy_coding"], "CABAC")
        self.assertTrue(pps["entropy_coding_mode_flag"])
        self.assertTrue(pps["transform_8x8_mode_flag"])

    def test_real_phone_aa_stream_is_baseline(self) -> None:
        sps_hex, pps_hex = FIXTURES["real_aa_20270102"]
        sps = analyzer.parse_sps(bytes.fromhex(sps_hex))
        pps = analyzer.parse_pps(bytes.fromhex(pps_hex))
        result = analyzer.analyze(annex_b(sps_hex, pps_hex))
        self.assertEqual(sps["profile"], "Baseline")
        self.assertEqual(sps["profile_idc"], 66)
        self.assertEqual(sps["constraint_flags"], 0x80)
        self.assertEqual(sps["level"], "3.1")
        self.assertEqual((sps["width"], sps["height"]), (800, 480))
        self.assertEqual(pps["entropy_coding"], "CAVLC")
        self.assertFalse(pps["transform_8x8_mode_flag"])
        self.assertEqual(result["hardware_envelope"], "within")

    def test_parse_slice_prefix_rejects_non_slice_nal(self) -> None:
        self.assertIsNone(analyzer.parse_slice_prefix(bytes.fromhex("67ffff")))


class DumpTests(unittest.TestCase):
    def test_nal_split_handles_three_and_four_byte_start_codes(self) -> None:
        data = (
            b"\x00\x00\x01\x09\xf0"
            b"\x00\x00\x00\x01\x67\x42\x00\x1e\x00"
            b"\x00\x00\x01\x68\xce\x00"
        )
        nals = analyzer.split_annex_b(data)
        self.assertEqual([nal[0] & 0x1F for nal in nals], [9, 7, 8])

    def test_baseline_dump_is_inside_measured_entrynav_envelope(self) -> None:
        result = analyzer.analyze(annex_b(*FIXTURES["baseline"]))
        self.assertEqual(result["hardware_envelope"], "within")
        self.assertEqual(result["sps"][0]["width"], 320)
        self.assertEqual(result["sps"][0]["height"], 240)
        self.assertEqual(result["pps"][0]["entropy_coding"], "CAVLC")
        self.assertFalse(result["pps"][0]["transform_8x8_mode_flag"])

    def test_high_dump_is_outside_measured_entrynav_envelope(self) -> None:
        result = analyzer.analyze(annex_b(*FIXTURES["high_cabac_8x8"]))
        self.assertEqual(result["hardware_envelope"], "outside")
        self.assertEqual(result["sps"][0]["profile"], "High")
        self.assertEqual(result["pps"][0]["entropy_coding"], "CABAC")
        self.assertTrue(result["pps"][0]["transform_8x8_mode_flag"])

    def test_picture_count_uses_first_mb_zero(self) -> None:
        sps_hex, pps_hex = FIXTURES["baseline"]
        # Real slice-header prefixes from the FFmpeg baseline fixture.  Only
        # the first three Exp-Golomb fields are needed to count a picture.
        idr = "6588840bf2628000abcc9ff8"
        p1 = "419a3817e11c5ffff845044fc428438e"
        p2 = "419a5405f84789ffffe117f11fc2b542"
        result = analyzer.analyze(annex_b(sps_hex, pps_hex, idr, p1, p2))
        self.assertEqual(result["picture_starts"], 3)
        self.assertEqual(result["idr_picture_starts"], 1)
        self.assertEqual(result["slices_by_type"]["I"], 1)
        self.assertEqual(result["slices_by_type"]["P"], 2)


if __name__ == "__main__":
    unittest.main()
