import hashlib
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from entrynav1_evfs_patch import (
    ORIGINAL_DEBUG_STUB,
    PATCHED_DEBUG_STUB,
    PATCHED_SHA256,
    STOCK_SHA256,
    build_patched_swfl,
)


class EvfsBuilderTest(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(len(STOCK_SHA256), 64)
        self.assertEqual(len(PATCHED_SHA256), 64)
        self.assertEqual(len(ORIGINAL_DEBUG_STUB), 8)
        self.assertEqual(len(PATCHED_DEBUG_STUB), 8)
        self.assertEqual(PATCHED_SHA256, "2e575f982bf8b8fefec95e281eeb349b870976d2b8a36bcec97061c99136eaf2")

    def test_builder_matches_known_patched_swfl(self):
        stock_path = os.environ.get("ENTRYNAV1_STOCK_SWFL")
        if not stock_path:
            self.skipTest("set ENTRYNAV1_STOCK_SWFL to the stock swfl_00002465.bin.130_026_001 file")
        stock = pathlib.Path(stock_path).read_bytes()
        patched = build_patched_swfl(stock)
        self.assertEqual(hashlib.sha256(patched).hexdigest(), PATCHED_SHA256)
        self.assertEqual(len(patched), len(stock))
        self.assertEqual(patched[:8], stock[:8])
        self.assertEqual(patched[-396:], stock[-396:])


if __name__ == "__main__":
    unittest.main()
