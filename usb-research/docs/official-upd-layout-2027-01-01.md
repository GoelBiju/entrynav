# Official UPD package layout and KISU filename matching

**Date:** 2027-01-01

**Scope:** offline inspection of two official EntryNav1 USB update packages and
static analysis of the matching `kisuswagnt` binary. No package was selected on
a head unit for this note and no live test was run.

## What this note adds

The clean-FAT32 test established the Update trigger and left two related
questions open:

- what layout an unmodified official `UPD*.bin` package has; and
- why official packages use uppercase SWIP/SWUP names while the KISU binary
  contains lowercase filename patterns.

This note records the package-level evidence and the static matching logic that
answers the case question. It does not repeat the libarchive or control-command
analysis already published in [entrynav-research](../../docs/kisu-update-feasibility-2026-12-30.md).
The extraction-before-signature order remains unproven.

## Packages inspected

Two official USB update packages were inspected offline:

| Package | Size (bytes) | Tar members | SWIP | SWUP |
| --- | ---: | ---: | ---: | ---: |
| `UPD07032.bin` | 38,471,680 | 13 | 1 | 12 |
| `UPD07044.bin` | 11,100,160 | 6 | 1 | 5 |

SHA-256:

- `UPD07032.bin`: `c09d91b5d41337595a7c0cd81c55d09624bb143d028abe4560a8706c293d8277`
- `UPD07044.bin`: `15e2d46690b498992d7d0b2cbdec63a5ef6744345459f2dc0a44254e2175468a`

Both are uncompressed GNU tar archives. All members are regular files at the
tar root, with flat uppercase names, mode `0666` and uid/gid `0`. The two SWIP
members are:

- `UPD07032.bin`: `SWIP_00001E40_130_017_025.xml`
- `UPD07044.bin`: `SWIP_00001E40_130_025_044.xml`

The packages stay outside Git. Only hashes and structural facts are recorded
here; the manifest text, VIN fields, signatures, descriptions and payload bytes
are not included.

## Manifest and member relationship

For both packages:

- The SWIP root is `<SWIP version="0.3.6" digalg="sha256" signalg="sha256withRSA">`
  and contains an XMLDSig block. This inspection did not validate the XMLDSig
  signature chain.
- `sweHeader/swipIdent` contains `processClass` (`SWIP`), an 8-hex-character
  `id`, and `mainVersion`, `subVersion` and `patchVersion` (three digits each).
  These fields produce the SWIP member name
  `SWIP_<id>_<main>_<sub>_<patch>.xml`.
- Each SWUP element has the same identity/version fields, an optional
  `subsystemID`, and a `HashValue` attribute. Its member name is
  `SWUP_<id>_<main>_<sub>_<patch>.bin`.
- Every manifest SWUP has a matching tar member with the exact expected name.
  Decoding its Base64 `HashValue` yields exactly the 32-byte SHA-256 digest of
  that member.

The inspected packages verify 12/12 (`UPD07032.bin`) and 5/5 (`UPD07044.bin`)
`HashValue` entries. This checks manifest-to-member integrity only; it is not a
signature or authenticity check.

Neither SWIP manifest contains a `ctrlcommand` element. These two packages
therefore cannot exercise the optional control-command branch on their own,
regardless of how its handling is resolved.

## KISU filename matching (static)

**Binary analysed:** `kisuswagnt`, 1,217,956 bytes, SHA-256
`98882ad472973ca2f629944108e2cafebca985f3ae4d1deebc121b51b9fea2d9`,
matching the hash in [the live baseline](live-baseline-2027-01-01.md).

The code was analysed with Ghidra 12.1.4; addresses below use image base
`0x8000`. The binary is stripped, so functions are named by address.

### USB package discovery

`ScanMntPointAndCtrlCmd` (`FUN_0006a660`) logs
`Scanning mount location <path> for proper SWPC package` and calls
`GetSweNamess` (`FUN_0007661c`) with the type `SWPC`. For that type,
`GetSweNamess` selects the pattern
`upd[0-9][0-9][0-9][0-9][0-9].bin` and starts the scan thread at
`FUN_00075198`.

That thread obtains directory entries through:

```c
scandir(path, &entries, match_filter, alphasort);
```

The filter callback at `FUN_0008e390` calls:

```c
fnmatch(pattern, d_name, 0x10);
```

On glibc, `0x10` is `FNM_CASEFOLD`. The binary links `libc.so.6`, and the flag
value was checked against the glibc headers. No pathname or period flag is set.
Consequently, the uppercase official filename `UPD07032.bin` matches the
lowercase pattern `upd#####.bin`; the package does not have to be renamed.

### Tar member validation

The tar-name pass at `FUN_00092940` reads entry names through
`archive_read_next_header` and `archive_entry_pathname`. `FUN_00072fb8` selects
the anchored pattern for the requested SWIP/SWUP type:

```text
^swip_[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]_[0-2][0-9][0-9]_[0-2][0-9][0-9]_[0-2][0-9][0-9].xml$
^swup_[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]_[0-2][0-9][0-9]_[0-2][0-9][0-9]_[0-2][0-9][0-9].bin$
```

`FUN_00091e94` compiles the selected pattern and matches the member name with:

```c
regcomp(&regex, pattern, 0x0b);
regexec(&regex, name, 0, NULL, 0);
```

`0x0b` is the glibc `REG_EXTENDED | REG_ICASE | REG_NOSUB` combination:
`1 | 2 | 8`. This is case-insensitive as well, so uppercase official member
names pass the anchored lowercase patterns.

The matching member pathname is kept in the result list; the regex does not
rewrite it. Downstream checks can therefore still be exact. For example,
`FUN_000734b4` uses `memcmp` when checking a returned SWUP name against an
expected name. The official packages satisfy those checks because the SWIP
manifest and the tar members both use the same uppercase names.

## What this resolves

- The uppercase/lowercase difference noted after the clean-stick test is a
  matching-flag detail, not a format mismatch. KISU's package discovery and tar
  SWIP/SWUP validation are case-insensitive, while the canonical names remain
  uppercase.
- For the pending unmodified-package test, keep the original filename and do
  not unpack or lowercase the package. Static analysis of
  `ScanMntPointAndCtrlCmd` and `GetSweNamess` indicates that the `SWPC` pass
  looks for the package file directly in the scanned USB path, which is the
  mount location in the clean-stick test. The unmodified `UPD*.bin` therefore
  belongs at the USB root. This is a static inference; the live test is still
  required to confirm it.
- `tools/inspect_upd.py` can verify the package hashes, member mapping and
  `HashValue` relationships offline before an unmodified package is used.

## Limits and remaining work

- No official package was inserted or selected on a unit for this note. The
  live processing of an unmodified package remains to be recorded.
- No claim is made that `UPD07032.bin` or `UPD07044.bin` is compatible with the
  `130.026.001` unit. Version, VIN-allowlist, signature and installation gates
  were not exercised. The XMLDSig blocks were observed but not validated.
- Neither package contains `ctrlcommand`, so the control-command branch and the
  extraction-before-signature order are not resolved here. Refer to the
  [KISU feasibility note](../../docs/kisu-update-feasibility-2026-12-30.md)
  and [bench test plan](../../docs/kisu-bench-test-plan-2026-12-30.md).
- The full population of `m_tar_file_filter_list` and
  `m_extract_file_filter_list` was not traced in this note. The anchored
  SWIP/SWUP validation above is a partial answer to the scanner's entry-name
  rules, not a proof that a hostile entry can survive the extraction filter.
- The SWIP scanner also has a short `SWIP_???.xml` filter and a lowercase
  `swip_...xml` filter selected by branch. The branch conditions were not fully
  traced; they do not affect the package-discovery finding above.

## Reproduce

Validate an official package without extracting it:

```sh
python3 tools/inspect_upd.py /path/to/UPD07032.bin
python3 tools/inspect_upd.py /path/to/UPD07044.bin
```

The tool prints the package hash, tar/member counts, SWIP name and identity
match, XMLDSig/`ctrlcommand` presence, and the `HashValue` match count. It does
not print VIN fields, manifest prose, signatures or payload bytes.

For the static findings, use the exact `kisuswagnt` hash above. Useful imports
for locating the paths are `fnmatch`, `regcomp`, `regexec` and `scandir`; the
function references are given in the sections above.

## Related documents

- [Live baseline](live-baseline-2027-01-01.md) — binary hashes and live KISU
  state.
- [Clean-FAT32 trigger test](clean-usb-trigger-test-2027-01-01.md) — the Update
  trigger and the original case question.
- [KISU USB test plan](kisu-usb-test-plan.md) — staged live validation and stop
  conditions.
- [entrynav-research KISU feasibility](../../docs/kisu-update-feasibility-2026-12-30.md)
  and [bench test plan](../../docs/kisu-bench-test-plan-2026-12-30.md)
  — extraction analysis and the remaining filter/ordering questions.
