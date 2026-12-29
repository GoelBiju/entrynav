# Artifact request — confirmed 130.026.001 EntryNav1

**Date:** 2026-12-29  
**Owner unit:** HWEL `00001703` `004.002.001`, BTLD `00001ABA` `130.026.001`,
CAFD `00000DED` `003.015.041`, with EVFS `00002465`, AFS `00002466`, APPKERN
`0000246D` and related SWFL all at `130.026.001`.

## Which PSdZData release?

PSdZData version, I-Step and SWFL version are three different things. Our car's
F101 read gives the exact SWFL versions to search for; it does not by itself
name one mandatory PSdZData release. Any Full PSdZData release that actually
contains the required SWFL containers at `130.026.001` is usable, regardless of
whether its release label matches the car's old 2015 factory I-Step.

Public evidence identifies these releases as containing the relevant 130.026.001
material:

| PSdZData release | Evidence |
|---|---|
| **4.55.11 Full** | Strongest direct evidence: Mahmoodali's offline inspection selected `00002465`, `00002466`, `0000246D` and `0000225E` at SWFL `130.026.001` from this release and decoded the four pairs successfully. |
| **4.63.11** | The independent cross-check's reference set was 4.63.11 and its static analysis covered 130.026.001, 130.016.001 and 010.006.019. |
| **4.63.22 Full** | Xander reports the full set extracted (341 GB expanded, 146,813 files) and the late-December 130.x analysis uses full EVFS/AFS materials. Exact 2465/2466/246D membership should be confirmed by directory/hash before relying on it. |

**Preferred minimum:** PSdZData **4.55.11 Full**, because the four exact
130.026.001 packages including APPKERN/246D were demonstrated from it in public
documentation. If only 4.63.11 or 4.63.22 is available, use it first if its
`swe/swfl` tree contains the exact package/version directories below.

Do not substitute a newer 130.x version such as 130.045 or 130.027 for
`130.026.001`: a nearby version is a different binary set, and kernel symbols
or branch behaviour may differ. PSdZData Lite is not sufficient for
EVFS/AFS/kernel containers; a Full/authorised extract is needed.

Before extracting, verify a release by checking for the exact package/version
directories/files:

```text
00002465 at 130.026.001   EVFS
00002466 at 130.026.001   AFS/AppFS
0000246D at 130.026.001   APPKERN
0000225E at 130.026.001   HMI/navigation application set (optional first pass)
```

A directory listing showing those IDs and versions, plus the `BINARY-HEADER`
XML identifiers and container hashes, is enough to confirm the right set before
transferring any large files.

## Why this is needed

The branch is now confirmed, but the exact binaries are not present locally.
Public BMW software updates contain only selected application packages and do
not include the EVFS, AFS rootfs or APPKERN for 130.026.001. PSdZData Lite lacks
the SWFL binaries. Without the matching APPKERN/rootfs we cannot independently:

- verify whether CVE-2012-2319 is present in this build's `hfsplus.ko` or derive
  branch-specific kernel addresses/gadgets;
- disassemble the exact `set_kmodule_asix` / udev / network logic;
- verify the reported KISU control-command path and signature gates;
- inspect `debug_mode_manager`, KISU config, firewall and systemd units.

## Minimum useful artifacts

All should match `130.026.001`; exact hashes and source PSdZData version are
requested. Please share privately and only if legally permitted. Nothing here
will be redistributed publicly or used to bypass BMW server authorisation.

### 1. APPKERN / kernel — SWFL `0000246D` `130.026.001`

- Original SWFL container or extracted kernel image (`zImage`/APPKERN).
- Uncompressed `vmlinux.elf` with symbols if available, and/or `System.map`.
- Kernel configuration (production IKCONFIG if embedded).
- Matching `hfsplus.ko` (or confirmation it is built in).
- SHA-256 of each file and the extraction method used.

For comparison, a public analysis of this branch reports a ZV-compressed
APPKERN expanding to 5,807,812 bytes; exact format/hash should be recorded.

### 2. Root filesystem — EVFS `00002465` / AFS `00002466` `130.026.001`

Specific files or path listing from the extracted tree:

- `/usr/bin/debug_mode_manager` (or exact path/version).
- `/etc/udev/rules.d/96-ethDLink.rules`.
- `startNET.sh` and any interface/network helper it calls.
- ASIX module files/module aliases and load/unload mechanism.
- Systemd units: `fw-debug-mode.service`, `sshd.service`, firewall units,
  `dlt.service`, debug target/units and symlink state under `*.wants/`.
- KISU binaries: `kisuswagnt`, update manager/recovery executable(s) and
  `kisuconf.ini` (including `SIGNVERIFYOPTION` context).
- Firmware integrity database location/format and relevant config under
  `/opt/system/etc/fw/`.

If the whole rootfs cannot be shared, a file listing plus the small named files
above is enough for the first verification pass.

### 3. Optional first-pass metadata

- Sanitized `package-map.json` / manifest for the 130.026.001 packages.
- SHA-256 of source SWFL containers.
- A short confirmation of the extraction tool/version and whether symlinks were
  preserved. (Missing symlinks matter for systemd enablement.)
- Any already-computed `readelf`/symbol summary for `debug_mode_manager`,
  `hfsplus.ko`, KISU binaries or HMI image decoder.

### 4. HMI/media packages (lower priority)

- `0000225E` / `0000225F` `130.026.001` only if needed for cover-art/HMI
  decoder mapping (DevIL/libpng/libjpeg versions, process UID and call path).

## Explicitly not requested

No VINs, serial numbers, customer data, NCD/FA/SVT backups, root password
hashes/plaintext, private keys, tokens, pairing material, raw captures or full
NAND/eMMC dumps. No credentials, keys or exploit details should be posted
publicly. Share only with the owner's consent and under the source owner's
redistribution terms.

## Where legitimate full data may come from

- BMW Aftersales Online System (AOS) or an authorised workshop/ISTA
  programming-data subscription, if the owner has lawful access.
- An owner/researcher who already extracted the matching 130.026.001 packages
  from an authorised PSdZData Full copy and is willing to share a private
  extract.
- A read-only hardware dump from an equivalent spare unit, with owner consent
  and safe handling of personal/vehicle data.

Unofficial mirrors, leaked credentials and bypassing BMW access controls are
out of scope.

## Suggested short request

> My car is confirmed on EntryNav1 130.026.001 (HWEL 00001703 004.002.001,
> BTLD 130.026.001, CAFD 00000DED 003.015.041). I do not have PSdZData Full.
> Could you privately share (or point me to an authorised source for) the
> extracted APPKERN 0000246D_130_026_001 kernel/vmlinux, config and hfsplus.ko,
> plus a file listing and the small rootfs files debug_mode_manager,
> 96-ethDLink.rules, startNET.sh and the KISU binaries/config? No VINs,
> credentials, raw dumps or public redistribution. I only need enough to verify
> the 130.026 static findings and identify whether HFS+ is exploitable on this
> exact branch.
