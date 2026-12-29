#!/usr/bin/env python3
"""Build the EntryNav1 EVFS debug-manager patch offline.

This is an OFFLINE image builder only. It does not contact a vehicle, derive
SecurityAccess keys, or perform the flash. It requires the exact stock
swfl_00002465.bin.130_026_001 (EVFS, version 130.026.001) and python-lzo.

The result is a candidate image for bench validation. It is not the developer's
byte-identical reconstruction: the developer's exact intermediate/final hashes
differ from this independent rebuild, so the image must be boot-tested on a
spare before it is trusted or flashed.

Usage:
    python tools/evfs_patch_builder.py \
        --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
        --output /path/to/swfl_00002465.patched.bin
"""
from __future__ import annotations

import argparse
import hashlib
import lzma
import struct
import sys
import zlib
from pathlib import Path

try:
    import lzo
except ImportError:  # pragma: no cover - dependency check
    print("ERROR: install python-lzo first (pip install python-lzo)", file=sys.stderr)
    raise SystemExit(2)

STOCK_SIZE = 30_223_722
STREAM_LEN = 0x01CD2BD6
DESC_LEN = 396

STOCK_SWFL_SHA256 = "6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7"
STOCK_UBI_SHA256 = "ea4edd7074745562469c4f5cd01464978afb049da6b68a18be80f865a11dc30b"
STOCK_MANAGER_SHA256 = "85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4"
PATCHED_MANAGER_SHA256 = "0ed3d47b0b122ec6f271d3d07132130d5f6bb914bc630bcd943b6fc14b33a8c0"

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


class BuildError(RuntimeError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build(stock_path: Path) -> bytes:
    raw = stock_path.read_bytes()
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

    # Compression settings match the stock header. The stock stream had a known
    # uncompressed size and no EOS padding; liblzma writes an EOS marker and its
    # stream is shorter, so zero-fill the fixed slot as the developer did. A
    # streaming decoder stops at the EOS marker; the target bootloader's handling
    # of the padding must be confirmed on a bench.
    filters = [{
        "id": lzma.FILTER_LZMA1,
        "preset": 6,
        "dict_size": 0x800000,
        "lc": 3,
        "lp": 0,
        "pb": 2,
    }]
    encoded = lzma.compress(bytes(patched_ubi), format=lzma.FORMAT_ALONE, filters=filters)
    header = bytearray(encoded[:13])
    header[5:13] = struct.pack("<Q", UBI_SIZE)
    encoded = bytes(header) + encoded[13:]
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

    # This builder verifies the node-level patch but does not implement a full
    # UBIFS extractor. Validate the produced image with ubireader and check the
    # extracted manager against PATCHED_MANAGER_SHA256 before any bench flash.
    print("Expected patched debug_mode_manager SHA-256 after extraction: %s" % PATCHED_MANAGER_SHA256)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-swfl", required=True, type=Path,
                        help="exact stock swfl_00002465.bin.130_026_001")
    parser.add_argument("--output", required=True, type=Path,
                        help="output path for the candidate patched SWFL")
    args = parser.parse_args()
    if args.output.resolve() == args.stock_swfl.resolve():
        print("ERROR: --output must not overwrite the stock SWFL", file=sys.stderr)
        return 2
    try:
        image = build(args.stock_swfl)
    except Exception as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1
    args.output.write_bytes(image)
    print("wrote %s" % args.output)
    print("size %d" % len(image))
    print("sha256 %s" % sha256(image))
    print("BENCH ONLY: this is an independently rebuilt candidate, not the developer's")
    print("byte-identical image. Do not flash the daily car before a successful bench boot.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
