#!/usr/bin/env python3
"""Build the EntryNav1 EVFS debug-manager bootstrapping image offline.

This is an OFFLINE image builder only. It does not contact a vehicle, derive
SecurityAccess keys, or perform the flash. It requires the exact stock
swfl_00002465.bin.130_026_001 (EVFS, version 130.026.001), python-lzo and a
locally built ``lzma1_noeos`` helper (source in ``lzma1_noeos.c`` in this
repository).

The builder updates both the LZO-compressed UBIFS data node containing
debug_mode_manager-3.9.0 and the active TNC index branch that records that
node's length. It then writes the stock-style known-size LZMA1 stream without
an end-of-payload marker. With the expected liblzma and python-lzo output this
reproduces the second-car hardware-validated SWFL at SHA-256
2e575f982bf8b8fefec95e281eeb349b870976d2b8a36bcec97061c99136eaf2.

This is the consolidated builder for the 130.026.001 implementation. It is
based on the second developer's corrected build, with reference to the first
developer's public EntryNav1 implementation.

The first developer's public MIT repository (BimmerSLO/entrynav1) has an
independent builder that produces a different, bench-tested SWFL at SHA-256
a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5.
That image leaves the active index branch at 2,043 while its data node reports
2,046, stores a plain rather than inverted CRC32 in the node CRC field, and
pads with 0xff. Both images booted on their reported units; this tool
deliberately follows the second developer's internally consistent build.

Build the helper once from the repository root:
    cc -O2 -o lzma1_noeos lzma1_noeos.c -llzma
    # macOS with Homebrew liblzma:
    cc -O2 -I/opt/homebrew/include -L/opt/homebrew/lib \
        -o lzma1_noeos lzma1_noeos.c -llzma

Usage:
    python3 entrynav1_evfs_patch.py STOCK_SWFL OUTPUT

The printed SHA-256 must be checked before any flash. Do not use this on the
daily car; it belongs on a spare with a verified restore path.
"""
from __future__ import annotations

import argparse
import hashlib
import lzma
import os
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

STOCK_SIZE = 30_223_722
STREAM_LEN = 0x01CD2BD6
DESC_LEN = 396
INDEX_NODE_PEB = 370
INDEX_NODE_OFFSET_IN_LEB = 38400
INDEX_NODE_LEN = 188
INDEX_BRANCH_SIZE = 20
UBIFS_COMMON_HDR_SIZE = 24
UBIFS_IDX_HDR_SIZE = 4
TARGET_LEB = 361
TARGET_LEB_OFFSET = 8712

STOCK_SWFL_SHA256 = "6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7"
STOCK_UBI_SHA256 = "ea4edd7074745562469c4f5cd01464978afb049da6b68a18be80f865a11dc30b"
STOCK_MANAGER_SHA256 = "85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4"
PATCHED_MANAGER_SHA256 = "0ed3d47b0b122ec6f271d3d07132130d5f6bb914bc630bcd943b6fc14b33a8c0"
PATCHED_UBI_SHA256 = "4ca5737b7bf913d0e171063ad4bcc33260137965f9cd5c25b0cae78158bf89bc"
PATCHED_SWFL_SHA256 = "2e575f982bf8b8fefec95e281eeb349b870976d2b8a36bcec97061c99136eaf2"

UBI_SIZE = 48_758_784
PEB = 363
PEB_SIZE = 131_072
DATA_OFFSET = 4096
LEB_SIZE = 126_976
UBIFS_NODE_OFFSET = 45_847_048  # target data-node header within the UBIFS volume
NODE_INTRA_OFFSET = UBIFS_NODE_OFFSET % LEB_SIZE

MANAGER_OFFSET_IN_BLOCK = 3104  # file offset 0x2C20 in the manager's third 4 KiB block
STOCK_INSTRUCTION_BYTES = bytes.fromhex("f04f2de995de4de2")
PATCHED_INSTRUCTION_BYTES = bytes.fromhex("0000a0e31eff2fe1")


class EvfsPatchError(RuntimeError):
    pass


BuildError = EvfsPatchError

ORIGINAL_DEBUG_STUB = STOCK_INSTRUCTION_BYTES
PATCHED_DEBUG_STUB = PATCHED_INSTRUCTION_BYTES
ORIGINAL_DEBUG_MANAGER_SHA256 = STOCK_MANAGER_SHA256
ORIGINAL_DEBUG_MANAGER_MD5 = "4bf630dede9ac52c48c01191f41ec398"
PATCHED_DEBUG_MANAGER_SHA256 = PATCHED_MANAGER_SHA256
PATCHED_DEBUG_MANAGER_MD5 = "0c2a961fd1a9165b6e412770daf05a4c"
DEBUG_MANAGER_SIZE = 29052
DEBUG_MANAGER_OFFSET = 0x2C20
DEBUG_MANAGER_PATH = "/bin/debug_mode_manager-3.9.0"

STOCK_SHA256 = STOCK_SWFL_SHA256
PATCHED_SHA256 = PATCHED_SWFL_SHA256
DEFAULT_LZMA_TOOL = Path(
    os.environ.get("LZMA1_NOEOS_TOOL", str(Path(__file__).with_name("lzma1_noeos")))
)


def load_lzo():
    try:
        import lzo
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise BuildError(
            "python-lzo is required (install it with: pip install python-lzo)"
        ) from exc
    return lzo


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def patch_index_node(index_node: bytes, old_len: int, new_len: int) -> bytes:
    """Update the TNC branch that records the target data node's length."""
    if len(index_node) != INDEX_NODE_LEN:
        raise BuildError("unexpected UBIFS index-node length")
    magic, crc, _sqnum, node_len, node_type, _group, _padding = struct.unpack_from(
        "<IIQIBBH", index_node, 0
    )
    if magic != 0x06101831 or node_type != 9 or node_len != INDEX_NODE_LEN:
        raise BuildError("unexpected UBIFS index-node header")
    if (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF != zlib.crc32(index_node[8:node_len], 0):
        raise BuildError("stock UBIFS index-node CRC does not verify")

    child_count, _level = struct.unpack_from(
        "<HH", index_node, UBIFS_COMMON_HDR_SIZE
    )
    branches_start = UBIFS_COMMON_HDR_SIZE + UBIFS_IDX_HDR_SIZE
    matches = []
    for branch in range(child_count):
        branch_offset = branches_start + branch * INDEX_BRANCH_SIZE
        lnum, offs, branch_len = struct.unpack_from(
            "<III", index_node, branch_offset
        )
        if lnum == TARGET_LEB and offs == TARGET_LEB_OFFSET:
            matches.append((branch_offset, branch_len))
    if len(matches) != 1:
        raise BuildError(
            "expected one active TNC index branch for the target node, found %d"
            % len(matches)
        )
    branch_offset, branch_len = matches[0]
    if branch_len != old_len:
        raise BuildError(
            "TNC branch length %d does not match the data-node length %d"
            % (branch_len, old_len)
        )

    patched = bytearray(index_node)
    struct.pack_into("<I", patched, branch_offset + 8, new_len)
    new_crc = (~zlib.crc32(bytes(patched[8:node_len]), 0)) & 0xFFFFFFFF
    struct.pack_into("<I", patched, 4, new_crc)
    return bytes(patched)


def compress_known_size(ubi: bytes, preset: int, tool: Path) -> bytes:
    """Encode the stock-style known-size LZMA1 stream without an EOPM."""
    if not tool.is_file() or not os.access(tool, os.X_OK):
        raise BuildError(
            "lzma1_noeos helper not found or not executable: %s\n"
            "compile it from lzma1_noeos.c first" % tool
        )
    with tempfile.TemporaryDirectory(prefix="evfs-lzma-") as temp_dir:
        source = Path(temp_dir) / "input.ubi"
        destination = Path(temp_dir) / "output.lzma"
        source.write_bytes(ubi)
        try:
            result = subprocess.run(
                [str(tool), str(source), str(destination), str(preset)],
                capture_output=True,
                text=True,
                timeout=600,
            )
        except OSError as exc:
            raise BuildError("could not execute %s: %s" % (tool, exc)) from exc
        if result.returncode != 0:
            raise BuildError(
                "lzma1_noeos failed: %s"
                % (result.stderr.strip() or result.stdout.strip())
            )
        encoded = destination.read_bytes()

    expected_header = (
        bytes([0x5D])
        + (8 << 20).to_bytes(4, "little")
        + len(ubi).to_bytes(8, "little")
    )
    if len(encoded) < 13 or encoded[:13] != expected_header:
        raise BuildError("lzma1_noeos returned an unexpected .lzma header")
    return encoded


def build_from_bytes(raw: bytes, lzma_tool: Path | None = None) -> bytes:
    lzo = load_lzo()
    if lzma_tool is None:
        lzma_tool = DEFAULT_LZMA_TOOL
    if len(raw) != STOCK_SIZE:
        raise BuildError("unexpected stock SWFL size: %d" % len(raw))
    if sha256(raw) != STOCK_SWFL_SHA256:
        raise BuildError("unexpected stock SWFL SHA-256; refusing to patch a different build")
    if raw[:8] != b"48758784":
        raise BuildError("unexpected EVFS size-prefix header")

    stream = raw[8:8 + STREAM_LEN]
    descriptor = raw[8 + STREAM_LEN:]
    if len(descriptor) != DESC_LEN:
        raise BuildError("unexpected SWE descriptor length: %d" % len(descriptor))
    if stream[:1] != b"\x5d" or struct.unpack_from("<I", stream, 1)[0] != 0x800000:
        raise BuildError("unexpected LZMA properties")
    if struct.unpack_from("<Q", stream, 5)[0] != UBI_SIZE:
        raise BuildError("unexpected LZMA uncompressed-size field")

    decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    ubi = decompressor.decompress(stream)
    if not decompressor.eof or len(ubi) != UBI_SIZE:
        raise BuildError("failed to decode the stock EVFS LZMA stream")
    if sha256(ubi) != STOCK_UBI_SHA256:
        raise BuildError("unexpected stock UBI SHA-256")

    # The EVFS volume stores the manager in UBIFS data node (lnum 361), which
    # resides at PEB 363 in this exact UBI image.
    ubi_offset = PEB * PEB_SIZE + DATA_OFFSET + NODE_INTRA_OFFSET
    node = bytearray(ubi[ubi_offset:ubi_offset + 2048])
    magic, crc, sqnum, old_len, node_type, _group, _padding = struct.unpack_from(
        "<IIQIBBH", node, 0
    )
    if magic != 0x06101831 or node_type != 1 or old_len != 2043:
        raise BuildError("unexpected UBIFS target data-node header")
    if struct.unpack_from("<I", node, 16)[0] != old_len:
        raise BuildError("UBIFS length field is not where expected")
    if (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF != zlib.crc32(bytes(node[8:old_len]), 0):
        raise BuildError("stock UBIFS node CRC does not verify")

    compressed = bytes(node[48:old_len])
    try:
        block = lzo.decompress(compressed, False, 4096)
    except Exception as exc:
        raise BuildError("could not decompress the stock LZO data node: %s" % exc) from exc
    if len(block) != 4096:
        raise BuildError("unexpected decompressed block length")

    manager_third_block = block
    if manager_third_block[MANAGER_OFFSET_IN_BLOCK:MANAGER_OFFSET_IN_BLOCK + 8] != STOCK_INSTRUCTION_BYTES:
        raise BuildError("reported check_debug_mode prologue is not present in the target block")
    patched_block = bytearray(block)
    patched_block[MANAGER_OFFSET_IN_BLOCK:MANAGER_OFFSET_IN_BLOCK + 8] = PATCHED_INSTRUCTION_BYTES

    patched_compressed = lzo.compress(bytes(patched_block), 9, False)
    new_len = 48 + len(patched_compressed)
    if new_len > 2048:
        raise BuildError("recompressed UBIFS node no longer fits its 2048-byte slot (%d bytes)" % new_len)
    patched_node = bytearray(node)
    patched_node[48:48 + len(patched_compressed)] = patched_compressed
    patched_node[48 + len(patched_compressed):2048] = b"\x00" * (2048 - 48 - len(patched_compressed))
    # UBIFS node header: magic[0:4], crc[4:8], sqnum[8:16], len[16:20], type[20].
    patched_node[16:20] = struct.pack("<I", new_len)
    new_crc = (~zlib.crc32(bytes(patched_node[8:new_len]), 0)) & 0xFFFFFFFF
    patched_node[4:8] = struct.pack("<I", new_crc)
    if struct.unpack_from("<I", patched_node, 16)[0] != new_len:
        raise BuildError("internal node-length update failed")
    if lzo.decompress(bytes(patched_node[48:new_len]), False, 4096) != bytes(patched_block):
        raise BuildError("recompressed node does not round-trip")

    if bytes(ubi[ubi_offset:ubi_offset + 2048]) != bytes(node):
        raise BuildError("target UBI node changed during build")
    patched_ubi = bytearray(ubi)
    patched_ubi[ubi_offset:ubi_offset + 2048] = patched_node

    # The TNC index branch records the data node's length and is part of the
    # active index tree. Updating the data node alone leaves UBIFS rejecting
    # the node at mount time.
    index_offset = (
        INDEX_NODE_PEB * PEB_SIZE + DATA_OFFSET + INDEX_NODE_OFFSET_IN_LEB
    )
    index_node = bytes(
        patched_ubi[index_offset:index_offset + INDEX_NODE_LEN]
    )
    patched_index_node = patch_index_node(index_node, old_len, new_len)
    patched_ubi[index_offset:index_offset + INDEX_NODE_LEN] = patched_index_node
    if sha256(bytes(patched_ubi)) == PATCHED_UBI_SHA256:
        print("patched UBI matches the hardware-validated build")
    else:
        print(
            "NOTE: patched UBI hash differs from the hardware-validated build; "
            "verify extracted contents before flashing"
        )

    # The stock boot image uses a known-size LZMA1 stream with no EOPM.
    encoded = compress_known_size(bytes(patched_ubi), 6, lzma_tool)
    if len(encoded) > STREAM_LEN:
        raise BuildError("rebuilt LZMA stream exceeds the fixed 8-byte/stream/descriptor layout")
    padded = encoded + b"\x00" * (STREAM_LEN - len(encoded))

    check = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    decoded = check.decompress(padded)
    if not check.eof or len(decoded) != UBI_SIZE or decoded != bytes(patched_ubi):
        raise BuildError("rebuilt LZMA stream does not round-trip")
    if any(check.unused_data):
        raise BuildError("non-zero padding in the LZMA slot")
    if 8 + len(padded) + len(descriptor) != STOCK_SIZE:
        raise BuildError("rebuilt SWFL layout has the wrong total size")

    output = b"48758784" + padded + descriptor

    if sha256(output) == PATCHED_SWFL_SHA256:
        print("patched SWFL matches the hardware-validated build")
    else:
        print(
            "NOTE: patched SWFL hash differs from the hardware-validated build; "
            "treat it as a new candidate and validate on a bench"
        )

    # This builder verifies the data node, index branch, LZO round-trip and
    # known-size LZMA stream. It does not implement a full UBIFS extractor.
    # Validate the produced image with ubireader and check the extracted
    # manager against PATCHED_MANAGER_SHA256 before any bench flash.
    print("Expected patched debug_mode_manager SHA-256 after extraction: %s" % PATCHED_MANAGER_SHA256)
    return output


def build_patched_swfl(stock: bytes, lzma_tool: Path | None = None) -> bytes:
    """Build the patched SWFL from in-memory stock bytes."""
    return build_from_bytes(stock, lzma_tool)


def build(stock_path: Path, lzma_tool: Path | None = None) -> bytes:
    return build_from_bytes(stock_path.read_bytes(), lzma_tool)


def build_command(stock_path: Path, output_path: Path, lzma_tool: Path | None = None) -> bytes:
    if output_path.resolve() == stock_path.resolve():
        raise EvfsPatchError("--output must not overwrite the stock SWFL")
    image = build(stock_path, lzma_tool)
    output_path.write_bytes(image)
    print("wrote %s" % output_path)
    print("size %d" % len(image))
    print("sha256 %s" % sha256(image))
    print("BENCH ONLY: do not flash the daily car before a successful bench boot")
    if sha256(image) == PATCHED_SWFL_SHA256:
        print("This matches the second-car hardware-validated SWFL.")
    else:
        print("WARNING: this is not the hardware-validated SWFL; treat it as an untested candidate.")
    return image


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stock_swfl", type=Path,
                        help="exact stock swfl_00002465.bin.130_026_001")
    parser.add_argument("output", nargs="?", type=Path,
                        default=Path("swfl_00002465_patched.bin"))
    parser.add_argument(
        "--lzma-tool",
        type=Path,
        default=DEFAULT_LZMA_TOOL,
        help="lzma1_noeos helper (default: ./lzma1_noeos)",
    )
    args = parser.parse_args(argv)
    try:
        build_command(args.stock_swfl, args.output, args.lzma_tool)
    except Exception as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
