# EntryNav1 USB Delivery Research

> **Research record:** this USB-only track was previously maintained as a
> standalone repository. It was moved into `entrynav-research` on 2027-01-02
> and now sits alongside the main EVFS and system research.

Research into getting a root shell on a first-generation BMW `HU_ENTRYNAV`
("EntryNav1") through a USB-delivered path, without requiring an OBD ENET
cable for the initial unlock.

**Status (2027-01-02):** a USB-delivered **root-level overwrite of an existing
file**, a batch USB root command channel and its clean field-mode installation
are now demonstrated on the project car. A crafted PAX tar named as an
`UPDxxxxx.bin` package makes KISU extract a symlink/hardlink chain and replace
the target file's bytes as root. The first live write targeted a harmless
`/var/tmp` marker; no update was installed. A udev rule delivered through the
same path runs a stick script as root, the debug switch was written from field
mode, and KISU installed the hook from a clean field-mode start after the
original 96 rule was restored. The car was left in field mode with OBD SSH and
DLT closed. The test hook was subsequently removed and the original 96 rule
restored, leaving no USB root channel on the car. A cable-free interactive
shell is still not built; the channel is batch-style.

In the rule-install tests, the abort-only package needed two **Update**
selections: KISU's first signature-extraction pass left only the SWIP symlink,
and a second selection wrote the target. The switch package was also run with
two selections. KISU then failed XML/schema validation and aborted without
rebooting. The udev rule and switch state became active only after a manual
head-unit restart. This is a property of the test flow, not a normal signed
update.

The first live clean-FAT32 test is archived in the
[live trigger test](docs/clean-usb-trigger-test-2027-01-01.md). The exploit and
its limits are in the
[KISU root file-write report](docs/kisu-root-file-write-2027-01-01.md).
The 2027-01-02 command-runner, recovery, switch-payload and clean-install tests
are in the [research log](docs/research-log.md).

Offline inspection of two official packages now records their tar layout and
shows that KISU's package and member-name matching is case-insensitive; the
live unmodified-package test is still pending. See the
[official package layout](docs/official-upd-layout-2027-01-01.md).

## Relationship to the EVFS work

The EVFS debug-manager patch is already the working route and is documented
in the [main EntryNav research record](../README.md).
It gives root over ENET after a raw EVFS flash, with per-car coding and SVK
handling.

This research track asks a different question:

> Can a stock unit be taken to debug mode from USB media alone?

The leading candidate is not the EVFS image copied to a stick. The normal
KISU update path verifies a signed package, whereas the EVFS method succeeds
through a raw low-level flash. A USB-only route therefore needs its own
initial primitive.

## Proven KISU extraction primitive

The matching `kisuswagnt` agent reaches a root-owned libarchive extraction
helper while reading SWIP signatures. The extractor uses libarchive `2.8.4`
with options `0xE7`, prepends `/tmp/kisu/` to each archive entry pathname, and
omits the secure symlink/no-dotdot protections. The entry-name filter checks
only the pathname and not the entry type.

A PAX tar containing two SWIP-named entries with different SWE IDs is accepted:

- a symlink entry with a valid SWIP name points at an existing target file;
- a hardlink-with-data entry links to the first extracted SWIP path and carries
  the replacement bytes;
- a dummy SWUP-named placeholder passes the package gate but never installs.

The signature stage extracts both SWIP entries. After extraction, the
placeholder contents fail SWIP XML/schema validation and KISU aborts without
installing anything. The second entry's write follows the first entry's
symlink and replaces the target's contents as root before that abort. The full
chain, test evidence and
limits are in the
[KISU root file-write report](docs/kisu-root-file-write-2027-01-01.md).

The known debug switch is:

```text
/var/opt/firewall/switch = 04 86
```

With the stock debug manager, that switch is reported to enable debug mode and
SSH after reboot. The exploit was used to overwrite this existing file from
field mode on 2027-01-02; after a restart the head unit returned in debug mode
with SSH and DLT open. A never-modified factory unit and cold-power persistence
remain untested.

## Verified live baseline

Read-only inspection of the owner's matching `130.026.001` unit on 2027-01-01
established:

- root SSH was available through the working EVFS debug state;
- `kisuswagnt`, `kisuswman`, `kisurecovery`, `kisuconf.ini`, the SWIP XSD and
  `libarchive.so.2.8.4` in the live unit match the previously extracted
  binaries and configuration;
- `kisuswagnt` and `kisuswman` run as root;
- `[SIGNVERIFYOPTION]` is `1` (SHA-256 verification);
- `/aufs/kisu` is a read-only ext4 partition and currently contains only
  `lost+found`; and
- no external USB mass-storage device was attached during the baseline
  capture.

Static inspection of the live `kisuswagnt` binary found the log sequence
`Mount point has changed...` → `Checking if Update Software Menu option has
been selected` → `Update Software Menu option selected, Starting SWPC
validation`, with an alternative message when the menu option is not selected.
The scan therefore appears to require both a USB mount event and the update
menu state. Details and hashes are in
[docs/live-baseline-2027-01-01.md](docs/live-baseline-2027-01-01.md).

No USB storage was inserted during that inspection, so the live runtime
trigger and the extraction order remain to be validated. Static evidence for
the scanner's filename matching and official package layout is in
[docs/official-upd-layout-2027-01-01.md](docs/official-upd-layout-2027-01-01.md).

## Scope

In scope:

- the KISU USB insertion, mount and software-update-menu trigger;
- the SWIP/control-command extraction path and its name filter;
- USB-side persistence that avoids flashing EVFS;
- a post-unlock way to reach SSH without an OBD ENET cable; and
- safer USB surfaces if KISU cannot be made to work.

Secondary or parked:

- `ceconn` accessory parsing: no identified bug; exhaustive fuzzing is not the
  first choice because it is a root daemon and a crash can disrupt USB;
- HFS+/CVE-2012-2319: a real kernel bug but no exploit, and it needs better
  crash observability before hardware trials;
- signed SWUP acceptance: normal update verification is real, and changing
  `SIGNVERIFYOPTION` requires an existing filesystem write.

Post-unlock Android Auto, CarPlay and HUD features are separate work. They are
not initial USB attack vectors.

## What would count as success

1. A package with valid SWIP/SWUP names reaches the KISU extraction path when
   **Update** is selected — **demonstrated on the project car**, including a
   clean field-mode test that began with the original 96 udev rule and no USB
   hook. A never-modified factory unit is still untested.
2. A harmless marker proves a root write outside the temporary extraction
   directory — **demonstrated (`/var/tmp` marker).**
3. The final debug-switch payload overwrites the switch and the stock manager
   enters debug mode after reboot — **verified from field mode on
   2027-01-02.**
4. The complete chain works from a field-mode start without a prior EVFS root
   shell during installation — **demonstrated; the test car had prior history
   and the clean state was prepared with debug root before the final reboot. A
   never-modified factory unit was not available.**
5. Root is reachable without an OBD ENET cable through a deliberate
   USB-only or no-extra-hardware channel — **demonstrated as a batch USB
   command runner. It requires the installed udev hook and a stick script; an
   interactive shell is still not built. The built-in Wi-Fi AP remains
   antenna-dependent.**

Success is a reversible debug/firewall state on a restorable bench unit, not
just a crash or a diagnostic message.

## Safety gates

- The project car is the owner's only test unit. The live tests used the
  deliberately enabled debug state for observation, full private storage
  backups, a harmless marker target first, and stops before any update
  installation. Field-mode operation and a warm-reboot transition were later
  tested; failed-write recovery and cold-power persistence remain untested.
- Start with a clean FAT32 stick, then unmodified official update packages.
- Do not place a modified SWIP on a vehicle until the extraction primitive has
  been proven offline and the stop conditions are reviewed.
- First target only a harmless marker; do not start with the debug switch,
  coding, EVFS or update/recovery state.
- Keep ENET and DLT available in the lab for observation even if the intended
  end-user delivery is USB-only.
- Never commit firmware, BMW update packages, private keys, root credentials,
  VINs or raw live captures.

The staged procedure and stop conditions are in
[docs/kisu-usb-test-plan.md](docs/kisu-usb-test-plan.md). See
[SECURITY.md](SECURITY.md) for data-handling and disclosure rules.

## Repository layout

```text
README.md
SECURITY.md
docs/
  live-baseline-2027-01-01.md
  kisu-usb-test-plan.md
  clean-usb-trigger-test-2027-01-01.md
  kisu-root-file-write-2027-01-01.md
  official-upd-layout-2027-01-01.md
  research-log.md
tools/
  README.md
  build_kisu_overwrite.py
  find_hu.py
  hu_ssh.py
  inspect_upd.py
tests/
  test_build_kisu_overwrite.py
  test_find_hu.py
  test_hu_ssh.py
  test_inspect_upd.py
```

Tools are added as they are validated. The discovery and SSH helpers contain no
credentials or default head-unit address. The package inspector reads local
files only and never extracts them.

## Tooling

The head unit's link-local address changes between sessions. Use the read-only
discovery helper first:

```sh
python3 tools/find_hu.py --local-ip <local-enet-ip>
```

It sends the UDP 6811 identification request, discards the vehicle identity
payload, and reads DID `172A` over HSFZ/UDS to print the current head-unit IP.
It does not open SSH or change a diagnostic session.

The live target offers only `ssh-rsa`/`ssh-dss` host keys, which current
OpenSSH clients may refuse. `plink` from PuTTY 0.81 can still connect with
legacy algorithms. The helper requires a pinned host-key fingerprint and passes
the password to `plink` through a temporary file rather than the command line:

```sh
python3 tools/hu_ssh.py \
  --ini /path/to/private/entrynav1.ini \
  --host <head-unit-ip> \
  --hostkey SHA256:<fingerprint> \
  'id; uname -a'
```

The password can instead come from `ENTRYNAV_SSH_PASSWORD` (or the existing
`ENTRYNAV_ROOT_PASSWORD` name). The username defaults to the INI's `[ssh]
username`, or `root`. No credential, default endpoint or private host-key
fingerprint is stored in this repository. See [tools/README.md](tools/README.md)
for requirements and safety notes.

`inspect_upd.py` validates an official `UPD*.bin` package offline without
extracting it:

```sh
python3 tools/inspect_upd.py /path/to/UPD07032.bin
```

It reports tar structure, the SWIP/SWUP name mapping, `HashValue` checks
against member SHA-256, and the presence of XMLDSig or `ctrlcommand`. It does
not print VIN fields, manifest prose, signatures or payload bytes. Use
`--json` for a machine-readable report.

## Related research

- [EntryNav research](../README.md) —
  EVFS route, KISU extraction analysis, HFS+ assessment and experiment register.
- [App packaging and USB delivery plan](../apps/README.md) — how the root hook
  is intended to bootstrap the car-side installer, and the separate rules for
  the host GUI, app catalog, packages and future car-side Apps page.
- [KISU pre-verification extraction assessment](../docs/kisu-update-feasibility-2026-12-30.md)
- [KISU bench test plan](../docs/kisu-bench-test-plan-2026-12-30.md)
- [Live root audit](../docs/live-root-audit-2027-01-01.md)
  and [software architecture](../docs/system-architecture.md)
- [XanderSDK33 hardware and on-car research](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering)

## Credits

The EVFS route and live root access come from the work published by
[BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) and the
[entrynav-dev](https://github.com/entrynav-dev) contributors. The KISU and
hardware findings build on XanderSDK33's public research and the
entrynav-research evidence record.

This project is unaffiliated with BMW, Magneti Marelli or NVIDIA. Use it only
on hardware you own or are authorised to test.
