#!/usr/bin/env python3
"""Inspect an Annex B H.264 dump from the EntryNav1 Android Auto client.

The SirNumb ``en1_aa``/``en1_aa_hw`` client writes every access unit it passes
to the video sink when ``EN1_AA_DUMP_H264=/path/file.h264`` is set.  This tool
parses the SPS/PPS in that dump, reports the negotiated profile and syntax,
and says whether the stream is inside the decode envelope measured for the
EntryNav1 Tegra 2 hardware decoder.

The measured codec envelope (CarPlay project, 130.026.001) is:
  * Baseline or Main profile,
  * CAVLC entropy coding (no CABAC),
  * no 8x8 transform.

Main/CABAC and High (with or without 8x8) produced black frames in those
tests.  Those measurements used progressive 800x480 streams; this tool
reports dimensions separately and does not assume that every test stream has
the same geometry.  It does not test the car, validate decoded pixel
correctness or modify a dump.

Examples:
    python3 tools/analyze_aa_h264_dump.py /tmp/aa-test/aa-hw.h264
    python3 tools/analyze_aa_h264_dump.py /tmp/aa-test/aa-hw.h264 --json
    python3 tools/analyze_aa_h264_dump.py dump.h264 --require-hw
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


PROFILE_NAMES = {
    44: "CAVLC 4:4:4 Intra",
    66: "Baseline",
    77: "Main",
    83: "Scalable Baseline",
    86: "Scalable High",
    88: "Extended",
    100: "High",
    110: "High 10",
    118: "Multiview High",
    122: "High 4:2:2",
    128: "Stereo High",
    134: "MFC High",
    135: "MFC Depth High",
    138: "Multiview Depth High",
    139: "Enhanced Multiview Depth High",
    244: "High 4:4:4 Predictive",
}

HIGH_PROFILE_IDS = {
    44,
    83,
    86,
    100,
    110,
    118,
    122,
    128,
    134,
    135,
    138,
    139,
    244,
}

START_CODE = re.compile(b"\x00\x00\x00?\x01")


class ParseError(ValueError):
    """The RBSP ended or contained a value outside the supported syntax."""


class BitReader:
    """MSB-first RBSP reader with Exp-Golomb support."""

    def __init__(self, rbsp: bytes) -> None:
        self.data = rbsp
        self.pos = 0
        self.end = len(rbsp) * 8

    def remaining(self) -> int:
        return max(0, self.end - self.pos)

    def bit(self) -> int:
        if self.pos >= self.end:
            raise ParseError("unexpected end of RBSP")
        value = (self.data[self.pos // 8] >> (7 - (self.pos % 8))) & 1
        self.pos += 1
        return value

    def flag(self) -> bool:
        return bool(self.bit())

    def u(self, count: int) -> int:
        if count < 0 or count > 32 or self.remaining() < count:
            raise ParseError("truncated u(%d)" % count)
        value = 0
        for _ in range(count):
            value = (value << 1) | self.bit()
        return value

    def ue(self) -> int:
        zeros = 0
        while self.bit() == 0:
            zeros += 1
            if zeros > 31:
                raise ParseError("Exp-Golomb prefix is too long")
        if zeros == 0:
            return 0
        return (1 << zeros) - 1 + self.u(zeros)

    def se(self) -> int:
        code_num = self.ue()
        return (code_num + 1) // 2 if code_num & 1 else -(code_num // 2)

    def more_rbsp_data(self) -> bool:
        """True when syntax remains before rbsp_trailing_bits()."""
        last_one = -1
        for index in range(self.end - 1, self.pos - 1, -1):
            if (self.data[index // 8] >> (7 - (index % 8))) & 1:
                last_one = index
                break
        return last_one > self.pos


def ebsp_to_rbsp(data: bytes) -> bytes:
    """Remove H.264 emulation-prevention bytes (00 00 03)."""
    out = bytearray()
    zeros = 0
    for value in data:
        if zeros >= 2 and value == 3:
            zeros = 0
            continue
        out.append(value)
        if value == 0:
            zeros += 1
        else:
            zeros = 0
    return bytes(out)


def split_annex_b(data: bytes) -> list[bytes]:
    """Return the complete NAL units, including the one-byte NAL header."""
    matches = list(START_CODE.finditer(data))
    nals: list[bytes] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(data)
        nal = data[match.end() : end]
        # A trailing zero may belong to the next four-byte start code.
        nal = nal.rstrip(b"\x00")
        if nal:
            nals.append(nal)
    return nals


def skip_scaling_list(bits: BitReader, size: int) -> None:
    last_scale = 8
    next_scale = 8
    for _ in range(size):
        if next_scale != 0:
            delta_scale = bits.se()
            next_scale = (last_scale + delta_scale + 256) % 256
        if next_scale != 0:
            last_scale = next_scale


def skip_sps_scaling_matrix(bits: BitReader, count: int) -> None:
    for index in range(count):
        if bits.flag():
            skip_scaling_list(bits, 16 if index < 6 else 64)


def skip_vui_payload(bits: BitReader) -> dict[str, int | bool | None]:
    fps_info: dict[str, int | bool | None] = {
        "num_units_in_tick": None,
        "time_scale": None,
        "fixed_frame_rate_flag": None,
    }
    if bits.flag():  # aspect_ratio_info_present_flag
        aspect_ratio_idc = bits.u(8)
        if aspect_ratio_idc == 255:  # Extended_SAR
            bits.u(16)
            bits.u(16)
    if bits.flag():  # overscan_info_present_flag
        bits.flag()
    if bits.flag():  # video_signal_type_present_flag
        bits.u(3)
        bits.flag()
        if bits.flag():  # colour_description_present_flag
            bits.u(8)
            bits.u(8)
            bits.u(8)
    if bits.flag():  # chroma_loc_info_present_flag
        bits.ue()
        bits.ue()
    if bits.flag():  # timing_info_present_flag
        num_units_in_tick = bits.u(32)
        time_scale = bits.u(32)
        fixed_frame_rate_flag = bits.flag()
        fps_info.update(
            num_units_in_tick=num_units_in_tick,
            time_scale=time_scale,
            fixed_frame_rate_flag=fixed_frame_rate_flag,
        )
    return fps_info


def parse_sps(nal: bytes) -> dict[str, Any]:
    if len(nal) < 2 or (nal[0] & 0x1F) != 7:
        raise ParseError("not an SPS NAL")
    bits = BitReader(ebsp_to_rbsp(nal[1:]))

    profile_idc = bits.u(8)
    constraint_flags = bits.u(8)
    level_idc = bits.u(8)
    sps_id = bits.ue()

    chroma_format_idc = 1
    separate_colour_plane_flag = False
    bit_depth_luma = 8
    bit_depth_chroma = 8
    seq_scaling_matrix_present = False
    if profile_idc in HIGH_PROFILE_IDS:
        chroma_format_idc = bits.ue()
        if chroma_format_idc == 3:
            separate_colour_plane_flag = bits.flag()
        bit_depth_luma = bits.ue() + 8
        bit_depth_chroma = bits.ue() + 8
        bits.flag()  # qpprime_y_zero_transform_bypass_flag
        seq_scaling_matrix_present = bits.flag()
        if seq_scaling_matrix_present:
            skip_sps_scaling_matrix(
                bits, 12 if chroma_format_idc == 3 else 8
            )

    bits.ue()  # log2_max_frame_num_minus4
    pic_order_cnt_type = bits.ue()
    if pic_order_cnt_type == 0:
        bits.ue()
    elif pic_order_cnt_type == 1:
        bits.flag()
        bits.se()
        bits.se()
        for _ in range(bits.ue()):
            bits.se()

    max_num_ref_frames = bits.ue()
    bits.flag()  # gaps_in_frame_num_value_allowed_flag
    pic_width_in_mbs = bits.ue() + 1
    pic_height_in_map_units = bits.ue() + 1
    frame_mbs_only_flag = bits.flag()
    if not frame_mbs_only_flag:
        bits.flag()  # mb_adaptive_frame_field_flag
    bits.flag()  # direct_8x8_inference_flag

    frame_crop_left = frame_crop_right = 0
    frame_crop_top = frame_crop_bottom = 0
    if bits.flag():  # frame_cropping_flag
        frame_crop_left = bits.ue()
        frame_crop_right = bits.ue()
        frame_crop_top = bits.ue()
        frame_crop_bottom = bits.ue()

    width = pic_width_in_mbs * 16
    height = pic_height_in_map_units * 16 * (2 - int(frame_mbs_only_flag))
    if frame_crop_left or frame_crop_right or frame_crop_top or frame_crop_bottom:
        if chroma_format_idc == 0 or separate_colour_plane_flag:
            crop_unit_x = 1
            crop_unit_y = 2 - int(frame_mbs_only_flag)
        else:
            sub_width_c = 2 if chroma_format_idc in (1, 2) else 1
            sub_height_c = 2 if chroma_format_idc == 1 else 1
            crop_unit_x = sub_width_c
            crop_unit_y = (2 - int(frame_mbs_only_flag)) * sub_height_c
        width -= crop_unit_x * (frame_crop_left + frame_crop_right)
        height -= crop_unit_y * (frame_crop_top + frame_crop_bottom)

    fps = None
    vui_timing = None
    if bits.flag():  # vui_parameters_present_flag
        vui_timing = skip_vui_payload(bits)
        num_units_in_tick = vui_timing["num_units_in_tick"]
        time_scale = vui_timing["time_scale"]
        if (
            isinstance(num_units_in_tick, int)
            and isinstance(time_scale, int)
            and num_units_in_tick > 0
        ):
            fps = round(time_scale / (2.0 * num_units_in_tick), 3)

    name = PROFILE_NAMES.get(profile_idc, "profile_idc=%d" % profile_idc)
    if profile_idc == 66 and constraint_flags & 0x40:
        name = "Constrained Baseline"
    level = "1b" if level_idc == 9 else "%d.%d" % divmod(level_idc, 10)

    return {
        "sps_id": sps_id,
        "profile_idc": profile_idc,
        "profile": name,
        "constraint_flags": constraint_flags,
        "level_idc": level_idc,
        "level": level,
        "chroma_format_idc": chroma_format_idc,
        "separate_colour_plane_flag": separate_colour_plane_flag,
        "bit_depth_luma": bit_depth_luma,
        "bit_depth_chroma": bit_depth_chroma,
        "seq_scaling_matrix_present_flag": seq_scaling_matrix_present,
        "max_num_ref_frames": max_num_ref_frames,
        "frame_mbs_only_flag": frame_mbs_only_flag,
        "width": width,
        "height": height,
        "fps": fps,
        "vui_timing": vui_timing,
        "raw": nal.hex(),
    }


def parse_pps(nal: bytes) -> dict[str, Any]:
    if len(nal) < 2 or (nal[0] & 0x1F) != 8:
        raise ParseError("not a PPS NAL")
    bits = BitReader(ebsp_to_rbsp(nal[1:]))
    pps_id = bits.ue()
    sps_id = bits.ue()
    entropy_coding_mode_flag = bits.flag()
    bottom_field_pic_order_present = bits.flag()
    num_slice_groups_minus1 = bits.ue()
    if num_slice_groups_minus1 != 0:
        raise ParseError(
            "PPS uses slice groups (num_slice_groups_minus1=%d); "
            "its extension flags are not parsed" % num_slice_groups_minus1
        )
    bits.ue()  # num_ref_idx_l0_default_active_minus1
    bits.ue()  # num_ref_idx_l1_default_active_minus1
    bits.flag()  # weighted_pred_flag
    bits.u(2)  # weighted_bipred_idc
    bits.se()  # pic_init_qp_minus26
    bits.se()  # pic_init_qs_minus26
    bits.se()  # chroma_qp_index_offset
    bits.flag()  # deblocking_filter_control_present_flag
    bits.flag()  # constrained_intra_pred_flag
    bits.flag()  # redundant_pic_cnt_present_flag

    transform_8x8_mode_flag: bool | None = False
    pic_scaling_matrix_present = False
    extension_parse_error = None
    if bits.more_rbsp_data():
        try:
            transform_8x8_mode_flag = bits.flag()
            pic_scaling_matrix_present = bits.flag()
            if pic_scaling_matrix_present:
                count = 6 + (2 if transform_8x8_mode_flag else 0)
                for index in range(count):
                    if bits.flag():
                        skip_scaling_list(bits, 16 if index < 6 else 64)
            bits.se()  # second_chroma_qp_index_offset
        except ParseError as exc:
            extension_parse_error = str(exc)
            transform_8x8_mode_flag = None

    return {
        "pps_id": pps_id,
        "sps_id": sps_id,
        "entropy_coding_mode_flag": bool(entropy_coding_mode_flag),
        "entropy_coding": "CABAC" if entropy_coding_mode_flag else "CAVLC",
        "bottom_field_pic_order_in_frame_present_flag": bool(
            bottom_field_pic_order_present
        ),
        "num_slice_groups_minus1": num_slice_groups_minus1,
        "transform_8x8_mode_flag": transform_8x8_mode_flag,
        "pic_scaling_matrix_present_flag": bool(pic_scaling_matrix_present),
        "extension_parse_error": extension_parse_error,
        "raw": nal.hex(),
    }


def parse_slice_prefix(nal: bytes) -> tuple[int, int, int] | None:
    """Return (first_mb_in_slice, slice_type % 5, pps_id), or None."""
    if not nal or (nal[0] & 0x1F) not in (1, 5):
        return None
    try:
        bits = BitReader(ebsp_to_rbsp(nal[1:]))
        first_mb = bits.ue()
        slice_type = bits.ue() % 5
        pps_id = bits.ue()
        return first_mb, slice_type, pps_id
    except ParseError:
        return None


def hardware_envelope(
    sps_by_id: dict[int, dict[str, Any]],
    pps_by_id: dict[int, dict[str, Any]],
    used_pps_ids: list[int],
) -> tuple[str, list[str]]:
    """Classify the stream against the EntryNav1 hardware results measured."""
    notes: list[str] = []
    ids = used_pps_ids or sorted(pps_by_id)
    if not ids:
        return "unknown", ["no PPS found in dump"]

    statuses: list[str] = []
    for pps_id in ids:
        pps = pps_by_id.get(pps_id)
        if pps is None:
            notes.append("slice references PPS %d, which is absent" % pps_id)
            statuses.append("unknown")
            continue
        sps = sps_by_id.get(int(pps["sps_id"]))
        if sps is None:
            notes.append(
                "PPS %d references SPS %s, which is absent"
                % (pps_id, pps["sps_id"])
            )
            statuses.append("unknown")
            continue
        if pps["extension_parse_error"] is not None:
            notes.append(
                "PPS %d extension parse failed: %s"
                % (pps_id, pps["extension_parse_error"])
            )
            statuses.append("unknown")
            continue
        transform_8x8 = pps["transform_8x8_mode_flag"]
        if transform_8x8 is None:
            notes.append("PPS %d 8x8 flag is unknown" % pps_id)
            statuses.append("unknown")
            continue
        if sps["profile_idc"] in (66, 77) and not pps["entropy_coding_mode_flag"]:
            statuses.append("within")
            if sps["profile_idc"] == 77:
                notes.append(
                    "Main profile with CAVLC is inside the measured EntryNav1 decode set"
                )
        else:
            statuses.append("outside")
            notes.append(
                "profile %s with %s%s is outside the measured EntryNav1 decode set"
                % (
                    sps["profile"],
                    pps["entropy_coding"],
                    ", 8x8" if transform_8x8 else "",
                )
            )

    if any(status == "outside" for status in statuses):
        return "outside", notes
    if all(status == "within" for status in statuses):
        return "within", notes
    return "unknown", notes


def analyze(data: bytes) -> dict[str, Any]:
    nals = split_annex_b(data)
    nal_counts: dict[str, int] = {}
    sps_by_id: dict[int, dict[str, Any]] = {}
    pps_by_id: dict[int, dict[str, Any]] = {}
    sps_order: list[int] = []
    pps_order: list[int] = []
    used_pps_ids: list[int] = []
    parse_errors: list[str] = []
    picture_count = 0
    idr_count = 0
    slices_by_type = {"P": 0, "B": 0, "I": 0, "SP": 0, "SI": 0}

    for index, nal in enumerate(nals):
        nal_type = nal[0] & 0x1F
        key = str(nal_type)
        nal_counts[key] = nal_counts.get(key, 0) + 1
        if nal_type == 7:
            try:
                parsed = parse_sps(nal)
                sps_id = int(parsed["sps_id"])
                if sps_id not in sps_by_id:
                    sps_order.append(sps_id)
                sps_by_id[sps_id] = parsed
            except ParseError as exc:
                parse_errors.append("NAL %d SPS: %s" % (index, exc))
        elif nal_type == 8:
            try:
                parsed = parse_pps(nal)
                pps_id = int(parsed["pps_id"])
                if pps_id not in pps_by_id:
                    pps_order.append(pps_id)
                pps_by_id[pps_id] = parsed
            except ParseError as exc:
                parse_errors.append("NAL %d PPS: %s" % (index, exc))
        elif nal_type in (1, 5):
            slice_info = parse_slice_prefix(nal)
            if slice_info is not None:
                first_mb, slice_type, pps_id = slice_info
                names = ("P", "B", "I", "SP", "SI")
                slices_by_type[names[slice_type]] += 1
                if pps_id not in used_pps_ids:
                    used_pps_ids.append(pps_id)
                if first_mb == 0:
                    picture_count += 1
                    if nal_type == 5:
                        idr_count += 1

    sps_list = [
        {key: value for key, value in sps_by_id[sps_id].items() if key != "raw"}
        for sps_id in sps_order
    ]
    pps_list = [
        {key: value for key, value in pps_by_id[pps_id].items() if key != "raw"}
        for pps_id in pps_order
    ]
    envelope, notes = hardware_envelope(sps_by_id, pps_by_id, used_pps_ids)
    if slices_by_type["B"]:
        notes.append(
            "B slices are present; the measured Baseline/Main-CAVLC tests "
            "did not separately assess B-slice handling"
        )

    return {
        "bytes": len(data),
        "nal_units": len(nals),
        "nal_types": dict(sorted(nal_counts.items(), key=lambda item: int(item[0]))),
        "sps": sps_list,
        "pps": pps_list,
        "sps_raw": [sps_by_id[sps_id]["raw"] for sps_id in sps_order],
        "pps_raw": [pps_by_id[pps_id]["raw"] for pps_id in pps_order],
        "used_pps_ids": used_pps_ids,
        "picture_starts": picture_count,
        "idr_picture_starts": idr_count,
        "slices_by_type": slices_by_type,
        "hardware_envelope": envelope,
        "notes": notes,
        "parse_errors": parse_errors,
    }


def format_report(path: Path, result: dict[str, Any]) -> str:
    lines = [
        "File: %s" % path,
        "Bytes: %d" % result["bytes"],
        "NAL units: %d  %s"
        % (
            result["nal_units"],
            " ".join(
                "type%s=%s" % (key, result["nal_types"][key])
                for key in result["nal_types"]
            ),
        ),
        "Picture starts: %d  IDR starts: %d"
        % (result["picture_starts"], result["idr_picture_starts"]),
        "Slices: "
        + " ".join(
            "%s=%d" % (key, value)
            for key, value in result["slices_by_type"].items()
            if value
        ),
    ]
    if not result["sps"]:
        lines.append("SPS: none parsed")
    for index, sps in enumerate(result["sps"]):
        lines.append(
            "SPS[{0}]: {1} profile_idc={2} constraints=0x{3:02x} "
            "level_idc={4} ({5}) {6}x{7} chroma={8} bit_depth={9}/{10} "
            "refs={11}".format(
                index,
                sps["profile"],
                sps["profile_idc"],
                sps["constraint_flags"],
                sps["level_idc"],
                sps["level"],
                sps["width"],
                sps["height"],
                sps["chroma_format_idc"],
                sps["bit_depth_luma"],
                sps["bit_depth_chroma"],
                sps["max_num_ref_frames"],
            )
        )
        if sps["fps"] is not None:
            lines.append("  VUI timing: %s fps" % sps["fps"])
    if not result["pps"]:
        lines.append("PPS: none parsed")
    for index, pps in enumerate(result["pps"]):
        lines.append(
            "PPS[{0}]: pps_id={1} sps_id={2} entropy={3} {4} "
            "transform_8x8={5} slice_groups={6}".format(
                index,
                pps["pps_id"],
                pps["sps_id"],
                pps["entropy_coding"],
                pps["entropy_coding_mode_flag"],
                pps["transform_8x8_mode_flag"],
                pps["num_slice_groups_minus1"],
            )
        )
    lines.append(
        "EntryNav1 measured hardware envelope: %s"
        % {
            "within": "WITHIN (confirm on the unit)",
            "outside": "OUTSIDE (software decoder expected)",
            "unknown": "UNKNOWN",
        }[result["hardware_envelope"]]
    )
    for note in result["notes"]:
        lines.append("Note: " + note)
    for error in result["parse_errors"]:
        lines.append("Parse error: " + error)
    lines.append(
        "Raw arrays are available in the JSON output (--json) for independent "
        "comparison with ffprobe."
    )
    lines.append(
        "This is a profile/syntax check only; it does not verify that the "
        "decoder produces correct pixels."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze the H.264 profile/syntax in an EN1 Android Auto "
            "EN1_AA_DUMP_H264 Annex B dump."
        )
    )
    parser.add_argument("dump", type=Path, help="H.264 dump from the client")
    parser.add_argument(
        "--json", action="store_true", help="print machine-readable JSON"
    )
    parser.add_argument(
        "--require-hw",
        action="store_true",
        help=(
            "exit 0 only when the stream is inside the measured EntryNav1 hardware "
            "decode envelope"
        ),
    )
    args = parser.parse_args(argv)

    try:
        data = args.dump.read_bytes()
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if not data:
        print("error: dump is empty", file=sys.stderr)
        return 2

    result = analyze(data)
    result["path"] = str(args.dump)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(format_report(args.dump, result))

    if args.require_hw:
        if result["hardware_envelope"] != "within":
            return 1
    return 0 if result["sps"] and result["pps"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
