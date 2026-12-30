#!/usr/bin/env python3
"""Synthetic tests for the EVFS builder's UBIFS index-node update."""

from __future__ import annotations

import importlib.util
import struct
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "evfs_patch_builder.py"
SPEC = importlib.util.spec_from_file_location("evfs_patch_builder", TOOL)
builder = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(builder)


def make_index_node(branches: list[tuple[int, int, int]]) -> bytes:
    node = bytearray(builder.INDEX_NODE_LEN)
    struct.pack_into("<IIQIBBH", node, 0, 0x06101831, 0, 35340,
                     builder.INDEX_NODE_LEN, 9, 0, 0)
    struct.pack_into("<HH", node, builder.UBIFS_COMMON_HDR_SIZE,
                     len(branches), 0)
    start = builder.UBIFS_COMMON_HDR_SIZE + builder.UBIFS_IDX_HDR_SIZE
    for index, (lnum, offset, length) in enumerate(branches):
        struct.pack_into("<III", node, start + index * builder.INDEX_BRANCH_SIZE,
                         lnum, offset, length)
    crc = (~zlib.crc32(node[8:builder.INDEX_NODE_LEN], 0)) & 0xFFFFFFFF
    struct.pack_into("<I", node, 4, crc)
    return bytes(node)


class IndexNodeTests(unittest.TestCase):
    def test_updates_target_branch_and_keeps_crc_valid(self) -> None:
        node = make_index_node([
            (361, 4816, 2053),
            (361, builder.TARGET_LEB_OFFSET, 2043),
            (361, 18576, 196),
        ])
        patched = builder.patch_index_node(node, 2043, 2046)
        start = builder.UBIFS_COMMON_HDR_SIZE + builder.UBIFS_IDX_HDR_SIZE
        target = start + builder.INDEX_BRANCH_SIZE
        lengths = [
            struct.unpack_from("<III", patched, start + i * builder.INDEX_BRANCH_SIZE)[2]
            for i in range(3)
        ]
        self.assertEqual(lengths, [2053, 2046, 196])
        self.assertEqual(
            struct.unpack_from("<I", patched, 4)[0]
            ^ 0xFFFFFFFF,
            zlib.crc32(patched[8:builder.INDEX_NODE_LEN], 0),
        )
        self.assertEqual(patched[:4], node[:4])
        self.assertNotEqual(struct.unpack_from("<I", patched, 4)[0],
                            struct.unpack_from("<I", node, 4)[0])
        self.assertEqual(patched[target + 12:], node[target + 12:])

    def test_rejects_wrong_old_length(self) -> None:
        node = make_index_node([
            (361, builder.TARGET_LEB_OFFSET, 2043),
        ])
        with self.assertRaises(builder.BuildError):
            builder.patch_index_node(node, 2042, 2046)

    def test_rejects_missing_target(self) -> None:
        node = make_index_node([
            (361, 4816, 2053),
            (361, 18576, 196),
        ])
        with self.assertRaises(builder.BuildError):
            builder.patch_index_node(node, 2043, 2046)

    def test_rejects_bad_crc(self) -> None:
        node = bytearray(make_index_node([
            (361, builder.TARGET_LEB_OFFSET, 2043),
        ]))
        node[4] ^= 0x01
        with self.assertRaises(builder.BuildError):
            builder.patch_index_node(bytes(node), 2043, 2046)


if __name__ == "__main__":
    unittest.main()
