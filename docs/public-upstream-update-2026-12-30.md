# Public upstream update: XanderSDK33 issue threads and BimmerSLO v1.0.0

**Reviewed:** 2026-12-30 (Europe/London)  
**Evidence scope:** public repository files, GitHub issues/PR metadata and comments,
and local offline rebuilds against our own PSdZData. No vehicle writes or live
vehicle tests were performed for this review.

**Later source revision:** XanderSDK33 subsequently published `a78037e`,
including a reported live hybrid/DLT read and revised route verdicts. That
delta is reviewed separately in
[xander-on-car-update-2027-01-01.md](xander-on-car-update-2027-01-01.md).
This document remains the record of the `8aafe66` review.

**Sources reviewed**

- [XanderSDK33/entrynav1 reverse engineering](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering)
  at `8aafe66`, including [issue #1](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1),
  [issue #2](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/2)
  and merged [PR #3](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/pull/3).
- [BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) at `caa2486`,
  including the [v1.0.0 release](https://github.com/BimmerSLO/entrynav1/releases/tag/v1.0.0)
  and its [EVFS patch report](https://github.com/BimmerSLO/entrynav1/blob/caa2486/docs/PATCH_REPORT.md).

**Credential handling:** the 130.x root credential was posted openly in Xander
issue #1 on 2026-12-29 and its value also appears in later comments. This
repository intentionally does not reproduce it. The BimmerSLO repository files
we scanned do not contain the plaintext credential; its SSH Exploiter instead
verifies an entered password against the root crypt hash in the stock EVFS.
The disclosure remains a post-entry credential issue, not a new entry route.

## 1. BimmerSLO/entrynav1 — v1.0.0 and multi-version EVFS builds

### 1.1 What changed since the initial `70788f5` release

The public repository moved from `70788f5` to `caa2486` with five commits:

- `af91242` — multi-version EVFS patches, INI configuration and a Tkinter SSH
  unlock GUI;
- `4690a5e` — PyInstaller windowed-EXE build option and launcher;
- `2af0aa9` — the PSdZData-driven **SSH Exploiter**;
- `6522859` — Windows release links;
- `caa2486` — the instruction to update the head unit to the latest I-Step and
  matching PSdZData before using the tools.

Tag/release **v1.0.0** was published on 2026-12-30. The release notes still say
the bench head unit was offline for final packaging: the 130.026.001 procedure
had been executed manually, but the new CLI/GUI wrappers were not rerun
end-to-end live in that build. The frozen SSH Exploiter self-test was run; the
live connect/read path was not.

Upstream now states that the HU should first be fully updated to the latest
I-Step with the latest matching PSdZData, and that the tool refuses a BTLD or
`SWFL_00002465` version mismatch. We record that as upstream guidance, not as a
technical finding established by our own tests. No update was performed on our
car during this review.

### 1.2 EVFS profiles, published hashes and validation status

The first developer's builder now covers all three `SWFL_00002465` versions in
our PSdZData tree:

| EVFS version | Debug manager | Stock SHA-256 | Patched SWFL SHA-256 | Validation status |
|---|---|---|---|---|
| `010_006_019` | `debug_mode_manager-3.5.0` | `85163e65f72673da8e9843bedd43b39d06b74bd1060415de358100b8b9722227` | `f18c8bb9d6cc610edd8392f7543e9b37d4eccb9f1d6abbaf5a4e7ce782de18b6` | Offline-built, not flashed |
| `130_016_001` | `debug_mode_manager-3.9.0` | `7c822251f4b3c98ff290763cacee1ca439025ca37e69a5c72b4f354389f92023` | `bcdc06fba654505c7d6a5b5555b456de5a94a47a88123b26463d41c00f6dd870` | Offline-built, not flashed |
| `130_026_001` | `debug_mode_manager-3.9.0` | `6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7` | `a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5` | Bench-verified path (the earlier `a44b39…` image) |

Our local rebuild with the published builder and our own stock files reproduced
all three patched hashes exactly. The upstream `test_evfs_builder.py` also
passed its two checks in our environment. That validates the **offline build
outputs**; it does not add boot evidence for the two new versions.

Two version-specific construction details are new:

- `010_006_019` uses the equivalent `mov r0,#0; mov pc,lr` stub
  (`0000a0e30ef0a0e1`) because its 2,040-byte aligned slot has no spare byte.
- `130_016_001` uses LZMA preset 7 (16 MiB dictionary) to fit its fixed
  30,241,120-byte stream slot; preset 6 produced an image larger than the slot.
  It round-trips, but that 16 MiB-dictionary image has not been booted.

### 1.3 The first developer's UBIFS construction is still different

Our decompressed comparison shows the same construction in all three published
first-developer images:

| EVFS version | Data-node length, stock → patched | Aligned slot | Stored patched data-node CRC | Padding after node | TNC index node |
|---|---:|---:|---|---|---|
| `010_006_019` | 2,038 → 2,040 | 2,040 | Plain `crc32(body)`, not inverted | None; the node fills the slot | Byte-identical to stock |
| `130_016_001` | 2,043 → 2,046 | 2,048 | Plain `crc32(body)`, not inverted | `ff ff` | Byte-identical to stock |
| `130_026_001` | 2,043 → 2,046 | 2,048 | Plain `crc32(body)`, not inverted | `ff ff` | Byte-identical to stock |

The stock images store the **inverted** CRC32 in the data-node header. For all
three versions the decompressed UBI is byte-identical to stock outside the
target node's aligned slot; the builder does not read or patch the TNC index
node. For `130_026_001` this is the previously recorded `a44b39…` difference:
the index branch still reports 2,043 while the data node reports 2,046. All
three images use an EOS-emitting LZMA-alone stream with the known-size header
rewritten, rather than stock's known-size LZMA1 without an end marker.

Only `130_026_001` has been booted on hardware. The two new images inherit the
same unresolved CRC/index/LZMA questions and have no boot evidence. The reason
UBIFS tolerates the `a44b39…` construction remains unexplained. The research
builder continues to reproduce the second developer's `2e575f98…` image for
comparison; the consolidated implementation now uses BimmerSLO's latest builder
and its `a44b39…` image. The new first-developer version profiles do not resolve
that difference.

### 1.4 SSH Exploiter and automatic L3/L4 key derivation

The new `ssh_exploiter.py` adds a PSdZData-driven GUI path:

1. select a PSdZData folder; it scans the security files and the
   `swfl_00002465`/`btld_00001aba` firmware files;
2. connect to the gateway, read VIN/IP/SVK and the HU's EVFS version;
3. compare the HU's BTLD/EVFS with the selected PSdZData and the stock-SWFL
   SHA-256 profile;
4. derive the L3 and L4 RSA private keys **in memory** from
   `sec_auth_l3.xml` / `sec_auth_l4.xml`, `sec_security.lic`,
   `sec_keyreference.xml` and the E-Sys logo passphrase in `resource.jar`;
5. locate the root crypt hash in the selected stock EVFS, verify the entered
   password against it (DES crypt for the two 130.x builds, MD5-crypt for
   `010_006_019`), and only then enable the patch/unlock action.

This is an automation of the existing L3/L4 key-extraction path documented in
[psdzdata-verification-2026-12-30.md](psdzdata-verification-2026-12-30.md), not
new key material. It is distinct from:
**L5/F028**, which still needs the separate L5 key and online authority; and
**SWE/SWUP package signing**, which is a different operation. It supplies no
evidence for the earlier unverified “SWE Creator” re-signing claim and does
not sign a modified SWFL. The visual key/value derivation upstream reports
matching the separately extracted local keys; we did not rerun the full GUI.

The release adds useful preconditions but does not absorb all of the second
developer's operational safety work. At `caa2486` the CLI and SSH Exploiter
still use the captured `F15A_DEFAULT` (the GUI allows a configured override),
and neither adds the second developer's charger-voltage gate or automatic
post-flash residual-mode cleanup. The v1.0.0 `restore` is more permissive than
the original: it no longer requires F101 to report the exact supported BTLD and
EVFS, and only warns on an EVFS mismatch. It still needs a responsive UDS path,
has no assume-BTLD fallback, leaves the `/var` debug switch and does not
restore NCD/CPS, `/coding` or the SVK. The second developer's handoff remains
the source for per-car F15A, voltage gating, cleanup and the prepared stock
fallback.

## 2. XanderSDK33 — latest issue-thread findings

The repository itself has not gained a file commit since the `8aafe66` README
update already reviewed here. Issue #1 grew from 44 to 49 comments; issue #2
has two comments and PR #3 remains merged. The new material is therefore
community evidence and corrections, not a new repository binary.

### 2.1 SoC correction for the 110.x teardown

The latest Xander README no longer states Tegra 3/T30 as settled for that unit.
It now says **Tegra 2/T20 is most likely** (UART-boot zImage strings include
`tegra20_*` and `board_p852`), but that the `900-60852` VCM and the ambiguous
`TEGRA_R19064A` string leave T20-versus-T30 unresolved until an on-car RCM PID
read: `0955:7820` for the T20 path or `0955:70xx/73xx` for T30.

This corrects the earlier attribution in our documents: the 110.x teardown is
XanderSDK33's work. The second developer's public repository is a fork of it;
that fork's `main` is behind upstream and its contribution branch is the source
of the merged 130.x cross-check. The absence of async UART on that baseboard
and the hidden card-edge USB0 remain physical observations, but they should not
be assigned to a settled SoC generation. Our own 130.026.001 kernel still
selects `CONFIG_ARCH_TEGRA_2x_SOC=y`; its hardware is independently T20-family
evidence.

### 2.2 Apple-authentication variant and coding findings (issue #2)

“HasAppleAuth” and “API_APPLE_AUTH_CHIP_ON_OFF” were raised in
[issue #2](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/2).
The second developer's
[reply](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/2#issuecomment-8155804896)
reports:

- `HasAppleAuth` is an AFS **variant property** in `system/etc/variants.xml`
  (130 entries, `Default=False`); the actual EntryNAV/EntryMED variants have
  `HasAppleAuth=True`. It follows the selected variant and is not a CAFD FDL
  field.
- `API_APPLE_AUTH_CHIP_ON_OFF` is a coding item under
  `TELEFON_TELEMATIK_ONLINE` and has an HMI label
  (`va_API_APPLE_AUTH_CHIP_ON_OFF`). A live 130.008 coding read reports it
  `aktiv`. Enabling the coding item does not prove an authentication chip is
  fitted.
- Whether the physical Apple authentication chip is populated, and its I²C or
  chip generation, still needs measurement. Related EN2-listing and
  `libBMWiAP`/`libApple_plugin`/`hidraw`/`/dev/i2c-0` evidence is software or
  design evidence, not a part-present measurement.

This is a relevant lead for Apple/iAP2 authentication work, not a shell,
code-execution, or CarPlay-projection result. It is recorded separately in
[apple-auth-variant-2026-12-30.md](apple-auth-variant-2026-12-30.md).

### 2.3 Working EVFS SSH method is now public

On 2026-12-30 the thread linked the BimmerSLO repository as a working SSH
result. Our own
[comment](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1#issuecomment-8223128683)
states that the current working method is the **EVFS patch**, initially
specific to `130.026.001`, with builds for other versions available but not yet
tested. This matches the BimmerSLO repository's own status: one
bench-verified version, two offline-only profiles.

The root credential was also posted in this thread on 2026-12-29. We do not
reproduce the value. Its significance is operational: once the debug switch
and `sshd` are enabled, the login credential is publicly known. Restrict the
debug state to a bench link and restore/disable it after research.

### 2.4 ESP32 test of the USB-Ethernet/SSH route was negative

A community
[report](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1#issuecomment-8221604062)
used an ESP32 USB gadget to emulate 27 USB-Ethernet/serial profiles on an
EntryNav1 in both plain field and hybrid (`TRACE=01`) modes. Its result:

- the two supported Ethernet identities, ASIX AX88772B (`0b95:772b`) and
  D-Link DUB-E100 (`2001:3c05`), mounted but produced no ASIX driver requests,
  no MII/EEPROM traffic, no link/ARP and no reachable listeners on
  `192.168.0.2`;
- only SMSC LAN9512 (`0424:ec00`), Prolific PL2303 (`067b:2303`) and a
  CDC-ACM profile produced driver requests; none produced RX frames;
- the reporter asks whether ASIX requires full debug mode instead of hybrid.

This is a **negative emulation result**, not a test with the physical supported
dongles. An ESP32 gadget may not reproduce the adapter's EEPROM, MII or timing
behaviour; the test did not establish full debug/F028 mode and there was no
independent replication. It does not test the claimed `eth0` hybrid listeners,
because the emulated interface never came up. It nevertheless weakens the
assumption that writing `TRACE=01` alone makes the USB-Ethernet path usable. The
real DUB-E100/AX88772B test remains unexecuted; the EVFS route does not depend
on it.

## 3. Effect on this project's assessment

- **EVFS remains the primary, now publicly replicated route.** The published
  implementation supports three EVFS builds offline, but only the
  `130.026.001` path has a reported bench boot and successful SSH. Our local
  rebuilds confirm the build hashes only.
- **The FIS story is not settled by these releases.** BimmerSLO's latest
  safety notes still say that leaving the modified debug manager active caused
  a reboot loop attributed to FIS. Xander's static analysis describes FIS as a
  detector, not a boot gate, and our own extraction confirmed the FIS database
  record. The two observations may both be true; causal attribution to FIS is
  not demonstrated by the public material we reviewed. The safe procedure
  remains to restore the original manager before rebooting; do not treat a
  detector-only conclusion as permission to leave the patched manager running.
  See the FIS discussion in [attack-vectors.md](attack-vectors.md) and
  [kisu-update-feasibility-2026-12-30.md](kisu-update-feasibility-2026-12-30.md).
- **L3/L4 automation does not close F028/L5 or sign a SWFL.** It lowers the
  work needed to obtain the programming and coding keys; it changes neither the
  L5 gate nor the separate package-signing question.
- **The USB-Ethernet fallback now has one negative community emulation test.**
  Keep it as an optional reconstruction experiment with physical adapters; do
  not present it as an expected SSH route.
- **The Apple-authentication finding is a variant/coding question.** It can be
  checked read-only with E-Sys on the car; it does not supply root execution or
  a working CarPlay stack.
- **At the time of this review, our own car and bench were untouched.** No
  step in this update was performed on a vehicle. The guarded live EVFS run on
  the project car happened afterwards, on 2027-01-01; see the
  [live run record](live-evfs-run-2027-01-01.md).
