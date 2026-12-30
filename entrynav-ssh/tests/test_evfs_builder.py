import hashlib
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from entrynav1_evfs_patch import (  # noqa: E402
    EVFS_VERSIONS,
    ORIGINAL_DEBUG_STUB,
    PATCHED_SHA256,
    STOCK_SHA256,
    build_patched_swfl,
)


class EvfsBuilderTest(unittest.TestCase):
    def test_profile_table_and_defaults(self):
        self.assertEqual(
            set(EVFS_VERSIONS), {"010_006_019", "130_016_001", "130_026_001"}
        )
        self.assertEqual(len(ORIGINAL_DEBUG_STUB), 8)
        self.assertEqual(len(STOCK_SHA256), 64)
        self.assertEqual(len(PATCHED_SHA256), 64)
        self.assertEqual(
            PATCHED_SHA256,
            "a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5",
        )
        for version, profile in EVFS_VERSIONS.items():
            self.assertEqual(profile["version"], version)
            self.assertEqual(len(profile["stock_sha256"]), 64)
            self.assertEqual(len(profile["patched_sha256"]), 64)
            self.assertLessEqual(
                profile["original_node_len"] + 48,
                profile["aligned_len"] + 48,
            )

    def test_builder_matches_all_known_patched_swfl(self):
        one = os.environ.get("ENTRYNAV1_STOCK_SWFL")
        directory = os.environ.get("ENTRYNAV1_STOCK_SWFL_DIR")
        if one:
            files = [pathlib.Path(one)]
        elif directory:
            files = sorted(pathlib.Path(directory).glob("swfl_00002465.bin.*"))
        else:
            self.skipTest(
                "set ENTRYNAV1_STOCK_SWFL or ENTRYNAV1_STOCK_SWFL_DIR to stock swfl_00002465 files"
            )
        if not files:
            self.skipTest("no stock swfl_00002465 files found")
        for path in files:
            with self.subTest(version=path.name):
                stock = path.read_bytes()
                version = path.name.rsplit(".", 1)[-1]
                if version not in EVFS_VERSIONS:
                    continue
                patched = build_patched_swfl(stock)
                self.assertEqual(
                    hashlib.sha256(patched).hexdigest(),
                    EVFS_VERSIONS[version]["patched_sha256"],
                )
                self.assertEqual(len(patched), len(stock))
                self.assertEqual(patched[:8], stock[:8])
                self.assertEqual(patched[-396:], stock[-396:])


if __name__ == "__main__":
    unittest.main()
