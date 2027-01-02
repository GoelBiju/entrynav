"""Offline tests for the read-only UPD package inspector."""

import base64
import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
import sys


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import inspect_upd  # noqa: E402


SWIP_IDENT = {
    "processClass": "SWIP",
    "id": "00001E40",
    "mainVersion": "130",
    "subVersion": "017",
    "patchVersion": "025",
}

SWUP_ENTRIES = [
    {
        "id": "00001E44",
        "mainVersion": "130",
        "subVersion": "008",
        "patchVersion": "020",
        "payload": b"synthetic-swup-payload-one",
    },
    {
        "id": "0000244D",
        "mainVersion": "130",
        "subVersion": "008",
        "patchVersion": "020",
        "payload": b"synthetic-swup-payload-two",
    },
]


def _swup_name(entry):
    return "SWUP_{}_{}_{}_{}.bin".format(
        entry["id"],
        entry["mainVersion"],
        entry["subVersion"],
        entry["patchVersion"],
    )


def _swip_name():
    return "SWIP_{}_{}_{}_{}.xml".format(
        SWIP_IDENT["id"],
        SWIP_IDENT["mainVersion"],
        SWIP_IDENT["subVersion"],
        SWIP_IDENT["patchVersion"],
    )


def _b64_sha256(data):
    return base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")


def _make_swip_xml(entries, hash_overrides=None, ctrlcommand=None, xmldsig=False):
    hash_overrides = hash_overrides or {}
    parts = [
        '<SWIP version="0.3.6" digalg="sha256" signalg="sha256withRSA" '
        'xmlns="http://bmw.com/2008/spc.data.swip">',
        "<sweHeader><swipIdent>",
    ]
    for field in ("processClass", "id", "mainVersion", "subVersion", "patchVersion"):
        parts.append(
            "<{0}>{1}</{0}>".format(field, SWIP_IDENT[field])
        )
    parts.append("</swipIdent></sweHeader><spcData>")
    for entry in entries:
        name = _swup_name(entry)
        hash_value = hash_overrides.get(name, _b64_sha256(entry["payload"]))
        parts.append(
            '<SWUP HashValue="{0}"><processClass>SWUP</processClass>'
            "<id>{1}</id><mainVersion>{2}</mainVersion>"
            "<subVersion>{3}</subVersion><patchVersion>{4}</patchVersion>"
            "</SWUP>".format(
                hash_value,
                entry["id"],
                entry["mainVersion"],
                entry["subVersion"],
                entry["patchVersion"],
            )
        )
    if ctrlcommand is not None:
        parts.append("<ctrlcommand>{}</ctrlcommand>".format(ctrlcommand))
    if xmldsig:
        parts.append(
            '<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#">'
            "<ds:SignedInfo/></ds:Signature>"
        )
    parts.append("</spcData></SWIP>")
    return "".join(parts).encode("utf-8")


def _write_package(
    path,
    *,
    entries=None,
    omit_members=(),
    hash_overrides=None,
    ctrlcommand=None,
    xmldsig=False,
    extra_entries=(),
    symlink=None,
):
    entries = SWUP_ENTRIES if entries is None else entries
    swip = _make_swip_xml(
        entries,
        hash_overrides=hash_overrides,
        ctrlcommand=ctrlcommand,
        xmldsig=xmldsig,
    )
    files = [(_swip_name(), swip)]
    for entry in entries:
        name = _swup_name(entry)
        if name not in omit_members:
            files.append((name, entry["payload"]))
    files.extend(extra_entries)
    with tarfile.open(path, "w", format=tarfile.GNU_FORMAT) as archive:
        for name, data in files:
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mode = 0o666
            info.uid = 0
            info.gid = 0
            info.mtime = 0
            archive.addfile(info, io.BytesIO(data))
        if symlink:
            info = tarfile.TarInfo(name=symlink)
            info.type = tarfile.SYMTYPE
            info.linkname = "target"
            info.mode = 0o777
            archive.addfile(info)
    return path


class InspectUpdTests(unittest.TestCase):
    def test_valid_package_passes_and_verifies_hashes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = _write_package(Path(temp_dir) / "UPD99999.bin", xmldsig=True)
            report = inspect_upd.inspect_package(path)

        self.assertEqual(report["result"], "ok", report["issues"])
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["swip"]["member"], _swip_name())
        self.assertTrue(report["swip"]["name_matches"])
        self.assertTrue(report["swip"]["xmldsig_present"])
        self.assertEqual(report["swip"]["ctrlcommand_count"], 0)
        self.assertEqual(report["swup"]["manifest_entries"], 2)
        self.assertEqual(report["swup"]["member_count"], 2)
        self.assertEqual(report["swup"]["hash_value_count"], 2)
        self.assertEqual(report["swup"]["hash_value_matches"], 2)
        self.assertEqual(report["tar"]["regular_files"], 3)
        self.assertIn("Result: OK", inspect_upd.format_report(report))

    def test_hash_mismatch_fails(self):
        first_name = _swup_name(SWUP_ENTRIES[0])
        with tempfile.TemporaryDirectory() as temp_dir:
            path = _write_package(
                Path(temp_dir) / "UPD99999.bin",
                hash_overrides={first_name: _b64_sha256(b"not-the-payload")},
            )
            report = inspect_upd.inspect_package(path)

        self.assertEqual(report["result"], "failed")
        self.assertEqual(report["swup"]["hash_value_count"], 2)
        self.assertEqual(report["swup"]["hash_value_matches"], 1)
        self.assertFalse(report["swup"]["entries"][0]["hash_value_matches"])
        self.assertTrue(
            any("does not match its manifest HashValue" in issue for issue in report["issues"])
        )

    def test_missing_swup_member_fails(self):
        missing_name = _swup_name(SWUP_ENTRIES[1])
        with tempfile.TemporaryDirectory() as temp_dir:
            path = _write_package(
                Path(temp_dir) / "UPD99999.bin", omit_members=(missing_name,)
            )
            report = inspect_upd.inspect_package(path)

        self.assertEqual(report["result"], "failed")
        self.assertEqual(report["swup"]["member_count"], 1)
        self.assertTrue(
            any(
                "SWUP member {} for manifest entry 2 is missing".format(missing_name)
                == issue
                for issue in report["issues"]
            )
        )

    def test_ctrlcommand_is_detected_without_printing_its_value(self):
        sentinel = "SYNTHETIC-CTRLCOMMAND-VALUE"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = _write_package(
                Path(temp_dir) / "UPD99999.bin", ctrlcommand=sentinel
            )
            report = inspect_upd.inspect_package(path)

        self.assertEqual(report["result"], "ok", report["issues"])
        self.assertEqual(report["swip"]["ctrlcommand_count"], 1)
        self.assertNotIn(sentinel, json.dumps(report))
        self.assertNotIn(sentinel, inspect_upd.format_report(report))

    def test_non_flat_and_non_regular_members_fail(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = _write_package(
                Path(temp_dir) / "UPD99999.bin",
                extra_entries=[("nested/note.txt", b"not expected")],
                symlink="unexpected-link",
            )
            report = inspect_upd.inspect_package(path)

        self.assertEqual(report["result"], "failed")
        self.assertIn("nested/note.txt", report["tar"]["non_flat"])
        self.assertIn("unexpected-link", report["tar"]["non_regular"])
        self.assertTrue(any("non-flat tar member" in issue for issue in report["issues"]))
        self.assertTrue(
            any("non-regular tar member" in issue for issue in report["issues"])
        )

    def test_json_cli_is_read_only(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            package_dir = Path(temp_dir)
            path = _write_package(package_dir / "UPD99999.bin")
            before = sorted(item.name for item in package_dir.iterdir())
            output = io.StringIO()
            with redirect_stdout(output):
                returncode = inspect_upd.main([str(path), "--json"])
            after = sorted(item.name for item in package_dir.iterdir())

        self.assertEqual(returncode, 0)
        self.assertEqual(before, after)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["result"], "ok")
        self.assertEqual(payload["swip"]["member"], _swip_name())
        self.assertEqual(payload["swup"]["hash_value_matches"], 2)
        self.assertEqual(payload["package"]["name"], "UPD99999.bin")


if __name__ == "__main__":
    unittest.main()
