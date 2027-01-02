#!/usr/bin/env python3
"""Read-only inspector for official EntryNav1 UPD*.bin USB update packages.

The helper reads tar headers and member streams in memory. It never extracts
files and does not print manifest prose, VIN fields, signatures or package
contents. Its output is limited to structural metadata and SHA-256 checks:

* the package hash and member summary (the JSON report includes the full
  inventory);
* the SWIP name derived from ``swipIdent``;
* the SWIP/SWUP name mapping and each ``SWUP HashValue``;
* the presence of an XMLDSig block and optional ``ctrlcommand`` elements.

Only Python's standard library is required.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ID_RE = re.compile(r"^[0-9A-Fa-f]{8}$")
VERSION_RE = re.compile(r"^[0-9]{3}$")


class UpdError(Exception):
    """Raised when the input cannot be read as a tar archive."""


def _local_name(tag: str) -> str:
    """Return the local part of an ElementTree tag without its namespace."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _attribute(element: ET.Element, name: str) -> Optional[str]:
    for key, value in element.attrib.items():
        if _local_name(key) == name:
            return value
    return None


def _child_text(element: ET.Element, name: str) -> Optional[str]:
    for child in element:
        if _local_name(child.tag) == name:
            return (child.text or "").strip()
    return None


def _member_kind(member: tarfile.TarInfo) -> str:
    if member.isfile():
        return "regular"
    if member.isdir():
        return "directory"
    if member.issym():
        return "symlink"
    if member.islnk():
        return "hardlink"
    if member.ischr():
        return "char_device"
    if member.isblk():
        return "block_device"
    if member.isfifo():
        return "fifo"
    return "other"


def _is_flat_name(name: str) -> bool:
    """Official packages contain only top-level flat member names."""
    return bool(name) and "/" not in name and "\\" not in name and name not in (".", "..")


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash_file(path: Path) -> Tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def _read_swip_ident(root: ET.Element) -> Dict[str, Optional[str]]:
    for element in root.iter():
        if _local_name(element.tag) != "swipIdent":
            continue
        return {
            field: _child_text(element, field)
            for field in (
                "processClass",
                "id",
                "mainVersion",
                "subVersion",
                "patchVersion",
            )
        }
    return {}


def _read_swup_entries(root: ET.Element) -> List[Dict[str, Optional[str]]]:
    entries: List[Dict[str, Optional[str]]] = []
    for element in root.iter():
        if _local_name(element.tag) != "SWUP":
            continue
        hash_value = _attribute(element, "HashValue")
        if hash_value is not None:
            hash_value = hash_value.strip()
        else:
            hash_value = _child_text(element, "HashValue")
        entries.append(
            {
                "processClass": _child_text(element, "processClass"),
                "id": _child_text(element, "id"),
                "mainVersion": _child_text(element, "mainVersion"),
                "subVersion": _child_text(element, "subVersion"),
                "patchVersion": _child_text(element, "patchVersion"),
                "hashValue": hash_value,
            }
        )
    return entries


def _valid_ident_parts(parts: Dict[str, Optional[str]]) -> bool:
    if not parts.get("id") or not ID_RE.fullmatch(parts["id"]):
        return False
    for field in ("mainVersion", "subVersion", "patchVersion"):
        if not parts.get(field) or not VERSION_RE.fullmatch(parts[field]):
            return False
    return True


def _expected_swip_name(parts: Dict[str, Optional[str]]) -> Optional[str]:
    if not _valid_ident_parts(parts):
        return None
    prefix = parts.get("processClass") or "SWIP"
    if prefix != "SWIP":
        return None
    return "SWIP_{}_{}_{}_{}.xml".format(
        parts["id"],
        parts["mainVersion"],
        parts["subVersion"],
        parts["patchVersion"],
    )


def _expected_swup_name(parts: Dict[str, Optional[str]]) -> Optional[str]:
    if not _valid_ident_parts(parts):
        return None
    return "SWUP_{}_{}_{}_{}.bin".format(
        parts["id"],
        parts["mainVersion"],
        parts["subVersion"],
        parts["patchVersion"],
    )


def inspect_package(package_path: Path) -> Dict[str, Any]:
    """Inspect an UPD package without extracting any member to disk."""
    package_path = Path(package_path)
    try:
        size_bytes, package_sha256 = _hash_file(package_path)
    except OSError as exc:
        raise UpdError("cannot read package: {}".format(exc)) from exc

    report: Dict[str, Any] = {
        "package": {
            "name": package_path.name,
            "size_bytes": size_bytes,
            "sha256": package_sha256,
        },
        "tar": {
            "member_count": 0,
            "regular_files": 0,
            "members": [],
            "non_regular": [],
            "non_flat": [],
            "duplicate_names": [],
        },
        "swip": {
            "member": None,
            "sha256": None,
            "root": {
                "name": None,
                "version": None,
                "digalg": None,
                "signalg": None,
            },
            "swip_ident": {},
            "canonical_name": None,
            "name_matches": None,
            "xmldsig_present": False,
            "ctrlcommand_count": 0,
        },
        "swup": {
            "manifest_entries": 0,
            "member_count": 0,
            "hash_value_count": 0,
            "hash_value_matches": 0,
            "entries": [],
            "unlisted_members": [],
        },
        "other_members": [],
        "issues": [],
        "warnings": [],
        "result": "failed",
    }
    issues: List[str] = report["issues"]
    warnings: List[str] = report["warnings"]

    try:
        archive = tarfile.open(package_path, mode="r:*")
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise UpdError("cannot open tar archive: {}".format(exc)) from exc

    try:
        with archive:
            try:
                members = archive.getmembers()
            except (tarfile.TarError, OSError, EOFError) as exc:
                raise UpdError("cannot read tar headers: {}".format(exc)) from exc

            report["tar"]["member_count"] = len(members)
            regular_by_name: Dict[str, tarfile.TarInfo] = {}
            all_by_name: Dict[str, tarfile.TarInfo] = {}
            for member in members:
                kind = _member_kind(member)
                report["tar"]["members"].append(
                    {"name": member.name, "size_bytes": member.size, "kind": kind}
                )
                if not _is_flat_name(member.name):
                    report["tar"]["non_flat"].append(member.name)
                if member.name in all_by_name:
                    report["tar"]["duplicate_names"].append(member.name)
                else:
                    all_by_name[member.name] = member
                if not member.isfile():
                    report["tar"]["non_regular"].append(member.name)
                    continue
                report["tar"]["regular_files"] += 1
                if member.name in regular_by_name:
                    continue
                regular_by_name[member.name] = member

            if report["tar"]["non_flat"]:
                issues.append(
                    "non-flat tar member name(s): "
                    + ", ".join(sorted(set(report["tar"]["non_flat"])))
                )
            if report["tar"]["non_regular"]:
                issues.append(
                    "non-regular tar member(s): "
                    + ", ".join(sorted(set(report["tar"]["non_regular"])))
                )
            if report["tar"]["duplicate_names"]:
                issues.append(
                    "duplicate tar member name(s): "
                    + ", ".join(sorted(set(report["tar"]["duplicate_names"])))
                )

            swip_candidates = sorted(
                name
                for name in regular_by_name
                if name.upper().startswith("SWIP_") and name.upper().endswith(".XML")
            )
            swip_member_name: Optional[str] = None
            if len(swip_candidates) != 1:
                issues.append(
                    "expected exactly one regular SWIP_*.xml member, found {}".format(
                        len(swip_candidates)
                    )
                )
                if swip_candidates:
                    swip_member_name = swip_candidates[0]
            else:
                swip_member_name = swip_candidates[0]

            swip_bytes: Optional[bytes] = None
            if swip_member_name is not None:
                report["swip"]["member"] = swip_member_name
                try:
                    extracted = archive.extractfile(regular_by_name[swip_member_name])
                    swip_bytes = extracted.read() if extracted is not None else b""
                except (tarfile.TarError, OSError, EOFError) as exc:
                    issues.append(
                        "cannot read SWIP member {}: {}".format(swip_member_name, exc)
                    )
                if swip_bytes is not None:
                    report["swip"]["sha256"] = _sha256_hex(swip_bytes)

            root: Optional[ET.Element] = None
            if swip_bytes is not None:
                try:
                    root = ET.fromstring(swip_bytes)
                except ET.ParseError as exc:
                    issues.append("cannot parse SWIP XML: {}".format(exc))

            if root is not None:
                root_name = _local_name(root.tag)
                report["swip"]["root"] = {
                    "name": root_name,
                    "version": _attribute(root, "version"),
                    "digalg": _attribute(root, "digalg"),
                    "signalg": _attribute(root, "signalg"),
                }
                if root_name != "SWIP":
                    issues.append("SWIP XML root is not <SWIP>")

                swip_ident = _read_swip_ident(root)
                report["swip"]["swip_ident"] = swip_ident
                canonical_name = _expected_swip_name(swip_ident)
                report["swip"]["canonical_name"] = canonical_name
                if canonical_name is None:
                    issues.append(
                        "SWIP swipIdent is missing or has an invalid name field"
                    )
                else:
                    matches = swip_member_name == canonical_name
                    report["swip"]["name_matches"] = matches
                    if not matches:
                        issues.append(
                            "SWIP member {} does not match canonical name {}".format(
                                swip_member_name, canonical_name
                            )
                        )

                report["swip"]["xmldsig_present"] = any(
                    _local_name(element.tag) == "Signature" for element in root.iter()
                )
                report["swip"]["ctrlcommand_count"] = sum(
                    1
                    for element in root.iter()
                    if _local_name(element.tag).lower() == "ctrlcommand"
                )

                manifest_entries = _read_swup_entries(root)
                report["swup"]["manifest_entries"] = len(manifest_entries)
                referenced: set[str] = set()
                entry_reports: List[Dict[str, Any]] = []
                for index, entry in enumerate(manifest_entries, start=1):
                    expected_name = _expected_swup_name(entry)
                    entry_report: Dict[str, Any] = {
                        "entry": index,
                        "member": expected_name,
                        "sha256": None,
                        "hash_value_matches": None,
                    }
                    if expected_name is None:
                        issues.append(
                            "SWUP manifest entry {} has missing or invalid name fields".format(
                                index
                            )
                        )
                        entry_reports.append(entry_report)
                        continue
                    referenced.add(expected_name)
                    member = regular_by_name.get(expected_name)
                    if member is None:
                        detail = (
                            "non-regular name collision"
                            if expected_name in all_by_name
                            else "missing"
                        )
                        issues.append(
                            "SWUP member {} for manifest entry {} is {}".format(
                                expected_name, index, detail
                            )
                        )
                        entry_reports.append(entry_report)
                        continue
                    try:
                        extracted = archive.extractfile(member)
                        payload = extracted.read() if extracted is not None else b""
                    except (tarfile.TarError, OSError, EOFError) as exc:
                        issues.append(
                            "cannot read SWUP member {}: {}".format(expected_name, exc)
                        )
                        entry_reports.append(entry_report)
                        continue
                    digest = hashlib.sha256(payload).digest()
                    entry_report["sha256"] = digest.hex()
                    hash_value = entry.get("hashValue")
                    if not hash_value:
                        issues.append(
                            "SWUP member {} has no manifest HashValue".format(
                                expected_name
                            )
                        )
                        entry_reports.append(entry_report)
                        continue
                    try:
                        expected_digest = base64.b64decode(hash_value, validate=True)
                    except (ValueError, TypeError):
                        issues.append(
                            "SWUP member {} has an invalid Base64 HashValue".format(
                                expected_name
                            )
                        )
                        entry_reports.append(entry_report)
                        continue
                    report["swup"]["hash_value_count"] += 1
                    matches = expected_digest == digest
                    entry_report["hash_value_matches"] = matches
                    if matches:
                        report["swup"]["hash_value_matches"] += 1
                    else:
                        issues.append(
                            "SWUP member {} does not match its manifest HashValue".format(
                                expected_name
                            )
                        )
                    entry_reports.append(entry_report)

                report["swup"]["entries"] = entry_reports
                report["swup"]["member_count"] = sum(
                    1 for name in regular_by_name if name.upper().startswith("SWUP_")
                )
                report["swup"]["unlisted_members"] = sorted(
                    name
                    for name in regular_by_name
                    if name.upper().startswith("SWUP_") and name not in referenced
                )
                if report["swup"]["unlisted_members"]:
                    warnings.append(
                        "SWUP member(s) not referenced by the manifest: "
                        + ", ".join(report["swup"]["unlisted_members"])
                    )

                report["other_members"] = sorted(
                    name
                    for name in regular_by_name
                    if name != swip_member_name
                    and not name.upper().startswith("SWUP_")
                )
                if report["other_members"]:
                    warnings.append(
                        "unexpected regular member(s): "
                        + ", ".join(report["other_members"])
                    )
            else:
                # Without a parsed manifest, still account for SWUP members.
                report["swup"]["member_count"] = sum(
                    1 for name in regular_by_name if name.upper().startswith("SWUP_")
                )
                report["swup"]["unlisted_members"] = sorted(
                    name
                    for name in regular_by_name
                    if name.upper().startswith("SWUP_")
                )

            if root is not None and report["swup"]["manifest_entries"] == 0:
                issues.append("SWIP manifest contains no SWUP entries")
    except UpdError:
        raise
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise UpdError("cannot read tar archive: {}".format(exc)) from exc

    report["result"] = "ok" if not issues else "failed"
    return report


def format_report(report: Dict[str, Any]) -> str:
    package = report["package"]
    swip = report["swip"]
    swup = report["swup"]
    tar = report["tar"]
    lines = [
        "File: {}".format(package["name"]),
        "SHA-256: {}".format(package["sha256"]),
        "Size: {} bytes".format(package["size_bytes"]),
        "Tar members: {} ({} regular file(s))".format(
            tar["member_count"], tar["regular_files"]
        ),
        "SWIP member: {}".format(swip["member"] or "(not found)"),
    ]
    if swip["canonical_name"]:
        lines.append("SWIP canonical name: {}".format(swip["canonical_name"]))
    if swip["name_matches"] is not None:
        lines.append(
            "SWIP name matches swipIdent: {}".format(
                "yes" if swip["name_matches"] else "no"
            )
        )
    root = swip["root"]
    if root["name"]:
        lines.append(
            "SWIP root: {} (version={}, digalg={}, signalg={})".format(
                root["name"], root["version"], root["digalg"], root["signalg"]
            )
        )
    lines.extend(
        [
            "XMLDSig block present: {}".format(
                "yes" if swip["xmldsig_present"] else "no"
            ),
            "ctrlcommand elements: {}".format(swip["ctrlcommand_count"]),
            "SWUP manifest entries: {}".format(swup["manifest_entries"]),
            "SWUP members: {}".format(swup["member_count"]),
            "SWUP HashValue checks matched: {}/{}".format(
                swup["hash_value_matches"], swup["hash_value_count"]
            ),
        ]
    )
    for warning in report["warnings"]:
        lines.append("Warning: {}".format(warning))
    if report["issues"]:
        lines.append("Issues:")
        for issue in report["issues"]:
            lines.append("  - {}".format(issue))
    else:
        lines.append("Issues: none")
    lines.append("Result: {}".format("OK" if report["result"] == "ok" else "FAILED"))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect an official EntryNav1 UPD*.bin tar package without "
            "extracting it or printing manifest prose, VIN fields, signatures "
            "or payload contents."
        )
    )
    parser.add_argument("package", type=Path, help="path to the UPD*.bin package")
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="emit the structured report as JSON",
    )
    args = parser.parse_args(argv)
    try:
        report = inspect_package(args.package)
    except UpdError as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 2
    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_report(report))
    return 0 if report["result"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
