#!/usr/bin/env python3
"""Build a patched EntryNav1 EVFS SWFL for every known PSdZData 00002465 version.

Supported stock SWFL versions:
  010_006_019  (debug_mode_manager-3.5.0)
  130_016_001  (debug_mode_manager-3.9.0, build variant)
  130_026_001  (debug_mode_manager-3.9.0, verified on the bench)

No BMW firmware is shipped or downloaded.  Supply your own stock SWFL from PSdZData.
The builder verifies its exact SHA-256, patches the in-memory image, LZMA-repacks it
to the original fixed stream slot and checks that the patched image is the expected one.
"""
from __future__ import annotations

import argparse
import hashlib
import lzma
import pathlib
import struct
import sys
import zlib

ORIGINAL_DEBUG_STUB = bytes.fromhex("f04f2de995de4de2")
CANONICAL_PATCH_STUB = bytes.fromhex("0000a0e31eff2fe1")   # mov r0,#0 ; bx lr
LZO_FIT_PATCH_STUB = bytes.fromhex("0000a0e30ef0a0e1")       # mov r0,#0 ; mov pc,lr
DEBUG_MANAGER_OFFSET = 0x2C20
UBI_BLOCK_OFFSET = 3104
UBI_BLOCK_LEN = 4096
UBI_DATA_HEADER = 48
UBI_MAGIC = bytes.fromhex("31181006")                         # UBIFS data-node magic

# All profile values below are public hashes/metadata from our own analysis; no key material.
EVFS_VERSIONS = {
    "010_006_019": {
        "version": "010_006_019",
        "stock_sha256": "85163e65f72673da8e9843bedd43b39d06b74bd1060415de358100b8b9722227",
        "stock_len": 30283707,
        "stream_len": 30283303,
        "ubi_len": 48103424,
        "node_offset": 0x26F0D8,
        "original_node_len": 2038,
        "aligned_len": 2040,
        "patched_stub": LZO_FIT_PATCH_STUB,
        "lzma_preset": 6,
        "debug_manager": "debug_mode_manager-3.5.0",
        "debug_manager_size": 210524,
        "original_debug_manager_sha256": "2d0d20b739b6c3ca407f8caa775bac323fd3e92db5d504fc15e7b27994cd798b",
        "original_debug_manager_md5": "c51acce2e54d48449e27d905a40a4202",
        "patched_debug_manager_sha256": "d1ec73e37697cad52b66445ca55b394573457dd444f442496a02f87f60c3306c",
        "patched_debug_manager_md5": "9f893ddbe2702245284e3551163741c8",
        "patched_sha256": "f18c8bb9d6cc610edd8392f7543e9b37d4eccb9f1d6abbaf5a4e7ce782de18b6",
    },
    "130_016_001": {
        "version": "130_016_001",
        "stock_sha256": "7c822251f4b3c98ff290763cacee1ca439025ca37e69a5c72b4f354389f92023",
        "stock_len": 30241524,
        "stream_len": 30241120,
        "ubi_len": 48758784,
        "node_offset": 0x1C69E8,
        "original_node_len": 2043,
        "aligned_len": 2048,
        "patched_stub": CANONICAL_PATCH_STUB,
        "lzma_preset": 7,  # 16 MiB dict needed to fit; stock uses 8 MiB but only 30,241,120 bytes fit
        "debug_manager": "debug_mode_manager-3.9.0",
        "debug_manager_size": 29052,
        "original_debug_manager_sha256": "b8a70cd18d61389da1b5873d3425a9d2aa85bd164055a6a472daf141a5be6f43",
        "original_debug_manager_md5": "3f03f804992181cc9375583cfdfaf353",
        "patched_debug_manager_sha256": "aeeed917d1a3412e5275ce17c4503c36323f0c674517a39d3167cfe7cbaae966",
        "patched_debug_manager_md5": "683565937105db708ec090429aab716b",
        "patched_sha256": "bcdc06fba654505c7d6a5b5555b456de5a94a47a88123b26463d41c00f6dd870",
    },
    "130_026_001": {
        "version": "130_026_001",
        "stock_sha256": "6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7",
        "stock_len": 30223722,
        "stream_len": 30223318,
        "ubi_len": 48758784,
        "node_offset": 0x2D63208,
        "original_node_len": 2043,
        "aligned_len": 2048,
        "patched_stub": CANONICAL_PATCH_STUB,
        "lzma_preset": 6,
        "debug_manager": "debug_mode_manager-3.9.0",
        "debug_manager_size": 29052,
        "original_debug_manager_sha256": "85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4",
        "original_debug_manager_md5": "4bf630dede9ac52c48c01191f41ec398",
        "patched_debug_manager_sha256": "0ed3d47b0b122ec6f271d3d07132130d5f6bb914bc630bcd943b6fc14b33a8c0",
        "patched_debug_manager_md5": "0c2a961fd1a9165b6e412770daf05a4c",
        "patched_sha256": "a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5",
    },
}

# Backward-compatible aliases for the original 130_026_001 verified target.
DEFAULT_VERSION = "130_026_001"
STOCK_SHA256 = EVFS_VERSIONS[DEFAULT_VERSION]["stock_sha256"]
PATCHED_SHA256 = EVFS_VERSIONS[DEFAULT_VERSION]["patched_sha256"]
PATCHED_DEBUG_STUB = EVFS_VERSIONS[DEFAULT_VERSION]["patched_stub"]
ORIGINAL_DEBUG_MANAGER_SHA256 = EVFS_VERSIONS[DEFAULT_VERSION]["original_debug_manager_sha256"]
ORIGINAL_DEBUG_MANAGER_MD5 = EVFS_VERSIONS[DEFAULT_VERSION]["original_debug_manager_md5"]
PATCHED_DEBUG_MANAGER_SHA256 = EVFS_VERSIONS[DEFAULT_VERSION]["patched_debug_manager_sha256"]
PATCHED_DEBUG_MANAGER_MD5 = EVFS_VERSIONS[DEFAULT_VERSION]["patched_debug_manager_md5"]
DEBUG_MANAGER_SIZE = EVFS_VERSIONS[DEFAULT_VERSION]["debug_manager_size"]
DEBUG_MANAGER_PATH = "/bin/" + EVFS_VERSIONS[DEFAULT_VERSION]["debug_manager"]


class EvfsPatchError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _import_lzo():
    try:
        import lzo  # python-lzo
    except ImportError as exc:
        raise EvfsPatchError("python-lzo is required for the EVFS builder: pip install python-lzo") from exc
    return lzo


def profiles():
    """Return the supported EVFS version profiles."""
    return EVFS_VERSIONS


def profile_for_stock(stock: bytes):
    digest = _sha256(stock)
    for profile in EVFS_VERSIONS.values():
        if digest == profile["stock_sha256"]:
            return profile
    raise EvfsPatchError(
        "unsupported SWFL SHA-256 %s; supported stock SWFL_00002465 versions: %s"
        % (digest, ", ".join(EVFS_VERSIONS))
    )


def profile_for_version(version):
    """version may be '130_026_001' or the version tuple from SVK."""
    key = ".".join(str(x) for x in version) if isinstance(version, (tuple, list)) else str(version)
    profile = EVFS_VERSIONS.get(key)
    if not profile:
        raise EvfsPatchError("SWFL_00002465 version %s is not patchable by this release" % key)
    return profile


def profile_for_patched(patched: bytes):
    digest = _sha256(patched)
    for profile in EVFS_VERSIONS.values():
        if digest == profile["patched_sha256"]:
            return profile
    raise EvfsPatchError("unrecognised patched SWFL SHA-256 %s" % digest)


def build_patched_swfl(stock: bytes) -> bytes:
    """Return the patched copy of a supported stock SWFL.  No files are written."""
    profile = profile_for_stock(stock)
    lzo = _import_lzo()
    if len(stock) != profile["stock_len"]:
        raise EvfsPatchError("unexpected stock length %d for %s" % (len(stock), profile["version"]))
    slen = profile["stream_len"]
    if stock[:8] != str(profile["ubi_len"]).encode("ascii"):
        raise EvfsPatchError("unexpected expanded-size prefix")
    if len(stock) != 8 + slen + 396:
        raise EvfsPatchError("unexpected EVFS stream/descriptor split")

    dec = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    try:
        ubi = dec.decompress(stock[8:8 + slen])
    except lzma.LZMAError as exc:
        raise EvfsPatchError("could not decompress the stock EVFS stream") from exc
    if not dec.eof or len(ubi) != profile["ubi_len"]:
        raise EvfsPatchError("unexpected expanded UBI size %d" % len(ubi))
    ubi = bytearray(ubi)

    off = profile["node_offset"]
    old_len = profile["original_node_len"]
    old_node = bytes(ubi[off:off + old_len])
    if old_node[:4] != UBI_MAGIC:
        raise EvfsPatchError("the expected UBIFS data node was not found at 0x%X" % off)
    if struct.unpack_from("<I", old_node, 16)[0] != old_len:
        raise EvfsPatchError("unexpected original UBIFS node length")
    if (old_node[20] != 1
            or struct.unpack_from("<I", old_node, 40)[0] != UBI_BLOCK_LEN
            or struct.unpack_from("<H", old_node, 44)[0] != 1):
        raise EvfsPatchError("unexpected UBIFS data-node fields (want data node, 4096, LZO)")

    try:
        block = lzo.decompress(old_node[UBI_DATA_HEADER:], False, UBI_BLOCK_LEN)
    except lzo.error as exc:
        raise EvfsPatchError("could not decompress the UBIFS LZO block") from exc
    if len(block) != UBI_BLOCK_LEN or block[UBI_BLOCK_OFFSET:UBI_BLOCK_OFFSET + 8] != ORIGINAL_DEBUG_STUB:
        raise EvfsPatchError("the expected original debug_mode_manager prologue was not found")

    new_block = bytearray(block)
    new_block[UBI_BLOCK_OFFSET:UBI_BLOCK_OFFSET + 8] = profile["patched_stub"]
    compressed = lzo.compress(bytes(new_block), 9, False)
    new_node = bytearray(old_node[:UBI_DATA_HEADER])
    new_node[16:20] = (UBI_DATA_HEADER + len(compressed)).to_bytes(4, "little")
    new_node += compressed
    new_node[4:8] = (zlib.crc32(new_node[8:]) & 0xFFFFFFFF).to_bytes(4, "little")
    if len(new_node) > profile["aligned_len"]:
        raise EvfsPatchError(
            "patched UBIFS node overflows its aligned slot (%d > %d)" %
            (len(new_node), profile["aligned_len"])
        )
    ubi[off:off + profile["aligned_len"]] = (
        bytes(new_node) + b"\xff" * (profile["aligned_len"] - len(new_node))
    )

    lz = lzma.compress(bytes(ubi), format=lzma.FORMAT_ALONE, preset=profile["lzma_preset"])
    if len(lz) < 13:
        raise EvfsPatchError("unexpected LZMA stream from compressor")
    lz = lz[:5] + profile["ubi_len"].to_bytes(8, "little") + lz[13:]
    if len(lz) > slen:
        raise EvfsPatchError(
            "recompressed stream is larger than the original fixed slot (%d > %d)" % (len(lz), slen)
        )
    lz = lz + b"\x00" * (slen - len(lz))
    result = stock[:8] + lz + stock[-396:]
    if len(result) != len(stock):
        raise EvfsPatchError("patched SWFL has unexpected length")
    if _sha256(result) != profile["patched_sha256"]:
        # Validate the produced image if a future liblzma packs differently; the device
        # only needs a valid LZMA stream, not our reference hash.
        dec2 = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        out = dec2.decompress(result[8:-396])
        if not dec2.eof or out != bytes(ubi):
            raise EvfsPatchError("rebuilt image failed its LZMA round-trip")
        raise EvfsPatchError(
            "rebuilt image round-trips but does not match the reference patched SHA-256 "
            "(got %s). Refusing to flash an unverified payload." % _sha256(result)
        )
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stock_swfl", type=pathlib.Path)
    ap.add_argument("output", nargs="?", type=pathlib.Path,
                    default=pathlib.Path("swfl_00002465_patched.bin"))
    args = ap.parse_args(argv)
    stock = args.stock_swfl.read_bytes()
    profile = profile_for_stock(stock)
    patched = build_patched_swfl(stock)
    args.output.write_bytes(patched)
    print("version   :", profile["version"])
    print("stock     SHA-256:", _sha256(stock))
    print("patched   SHA-256:", _sha256(patched))
    print("debug mgr :", profile["debug_manager"])
    print("wrote", args.output, "(%d bytes)" % len(patched))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except EvfsPatchError as exc:
        print("error:", exc, file=sys.stderr)
        raise SystemExit(2)
