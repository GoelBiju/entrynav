# Research log

## 2027-01-01 — repository created; live KISU baseline recorded

- Created this repository for USB-only EntryNav1 delivery work, separate from
  the working EVFS route.
- Root SSH was available for read-only inspection through the debug state.
- Downloaded and hashed the live KISU binaries and configuration. They match
  the exact `130.026.001` artifacts previously extracted from PSdZData:
  `kisuswagnt`, `kisuswman`, `kisurecovery`, `kisuconf.ini`, the SWIP XSD and
  `libarchive.so.2.8.4`.
- Confirmed `kisuswagnt` and `kisuswman` run as root, and that
  `SIGNVERIFYOPTION` is `1`.
- Confirmed `/aufs/kisu` is a read-only ext4 partition on `mmcblk0p5` and
  contained only `lost+found` at baseline. `/var` is a separate writable ext4
  partition.
- No external USB mass-storage device was attached. `/media` was empty; USB
  storage, FAT and HFS modules are present on the unit.
- Static inspection of the live KISU agent found the USB mount/menu trigger
  sequence in the log strings and in the function at `0x30bbc`. The scan path
  appears to require the Software Update menu state, not insertion alone.
- D-Bus contains both KISU services. Read-only introspection did not reveal an
  obvious scan-trigger method. No state-changing D-Bus calls were made.
- Captured passive DLT traffic; no scan occurred because no USB mass-storage
  device was inserted. No payload was run and no head-unit file was modified
  for this baseline.

Next: insert a clean FAT32 stick, capture mount/DLT behaviour, and open the
Software Update menu. Do not use a modified archive on the vehicle.

## 2027-01-01 — repository made public; initial SSH helper added

- Made the repository public by owner decision.
- Added `tools/hu_ssh.py`, a credential-free wrapper for the legacy-compatible
  PuTTY `plink` client. It requires an explicit endpoint and pinned host key,
  reads the password from the environment or a private INI file, and passes it
  to `plink` through a temporary file rather than command-line arguments.
- Added offline tests for credential resolution and the no-password-in-argv
  property. No credentials or lab endpoints are stored in the repository.

## 2027-01-01 — ENET discovery helper and deeper live audit

- The head unit received a new link-local address after the car was revisited.
  Added `tools/find_hu.py`, which locates the gateway on UDP 6811 and reads the
  current HU IPv4 through HSFZ/UDS DID `172A`. The identity payload from the
  discovery response is deliberately discarded. It also handles the UDS
  response-pending (`7F .. 78`) case.
- The helper is read-only and passed eleven offline tests plus a live discovery
  run. It is intended to supply `--host` to `hu_ssh.py`; it does not open SSH.
- Live root/firewall review found that TCP 2021 (WiCoME `scp`) and 2011/6010
  (NATP) are reachable only in the debug profile, not field or field-hybrid.
  SSH is debug-only; DLT 3490 is allowed in hybrid/debug. No listener was
  found on 3804/3806/48925/65200 during the audit. These are post-debug
  research candidates, not initial USB delivery paths.
- The full KISU/USB scope, live evidence and safety plan remain in this
  repository; the complete system context is in
  [the architecture document](../../docs/system-architecture.md)
  and [live root audit](../../docs/live-root-audit-2027-01-01.md).

## 2027-01-01 — Clean FAT32 insertion and trigger test

- A clean FAT32 stick was inserted. CEConn mounted `/dev/sda1` at
  `/media/<volume-uuid>` with `rw,nosuid,noexec,noatime`; the media indexer
  enumerated it and found no playable files.
- The mount is read-write despite both CEConn configuration files containing
  `MOUNT_READONLY=YES`. The DLT worker log records `coding_ro:false` and mount
  flag 1034 (no `MS_RDONLY`). CEConn's `IsMountReadonly()` uses a
  coding/runtime branch in the custom environment. This is not an EVFS,
  debug-manager, firewall or SSH effect.
- Insertion alone and merely opening the Software Update screen produced no
  KISU scan. Selecting **Update** (with Show current version / Update /
  Restore on screen) started SWIP signature scanning of the mounted USB path.
- DLT showed `mount location: /media/<volume-uuid>`, agent detection state,
  `ThreadScanDirectoryByFilter`, zero SWE names and `No Valid updated in the
  USB medium`. No `/tmp/kisu` control-command directory was created.
- This resolves the earlier scan-location conflict: KISU scans the mounted USB
  mount when Update is selected. It does not yet prove that a real SWIP
  reaches extraction or that the control-command branch runs pre-signature.
- No installation action was selected beyond Update; no update package was
  present. The full evidence is in
  [clean-usb-trigger-test-2027-01-01.md](clean-usb-trigger-test-2027-01-01.md).

## 2027-01-01 — Official UPD package layout and filename-case analysis

- Inspected two official UPD packages offline: `UPD07032.bin` (38,471,680
  bytes, 13 tar members: one SWIP and 12 SWUP payloads) and `UPD07044.bin`
  (11,100,160 bytes, one SWIP and five SWUP payloads). Both are uncompressed
  GNU tar archives with flat, uppercase member names.
- Verified every SWUP manifest `HashValue` as Base64 SHA-256 of its tar member
  (12/12 and 5/5). The SWIP and SWUP names map directly from manifest identity
  and version fields. Neither manifest contains `ctrlcommand`; both carry an
  XMLDSig block whose signature chain was not validated.
- Static inspection of the exact live `kisuswagnt` binary found that the USB
  `SWPC` scan uses `fnmatch` with `FNM_CASEFOLD`, and that tar SWIP/SWUP member
  validation compiles the anchored lowercase patterns with `REG_ICASE`. The
  uppercase/lowercase mismatch noted after the clean-stick test is a
  matching-flag detail, not a requirement to lowercase files.
- Added `tools/inspect_upd.py` and offline synthetic tests to validate package
  structure without extraction. The next live step remains the unmodified
  official-package test; no package was selected on a unit for this entry.
- Full detail: [official-upd-layout-2027-01-01.md](official-upd-layout-2027-01-01.md).

## 2027-01-01 — KISU package parsing and root file overwrite

- A loose, signed SWIP XML placed directly on the USB root was not scanned.
  The Update action looks for an `UPDxxxxx.bin` package container. A minimal
  package probe confirmed that the first package-name filter is
  `upd[0-9]{5}.bin`.
- The SWIP name regexes are compiled with flags `0xB`. On the target's glibc
  2.15 that is `REG_EXTENDED|REG_ICASE|REG_NOSUB`, not `REG_NEWLINE`. A
  newline-bearing entry-name probe that had appeared valid in a macOS harness
  was rejected on the car. The exact Linux interpretation is required.
- A two-entry PAX tar with two SWIP versions of the same SWE ID showed that the
  control-command stage selects one latest SWIP version per ID. The selected
  entry was extracted. Reaching the separate SWIP-signature read requires a
  SWUP-named entry in the package.
- A PAX tar with two SWIPs bearing different SWE IDs, a symlink entry and a
  hardlink-with-data entry, plus a dummy SWUP filename, reached
  `Read Packages for SWIP signature`. KISU extracted the pair into `/tmp/kisu/`.
  The hardlink body was written through the symlink, replacing an existing
  root-owned `/var/tmp` marker. DLT then recorded `Aborting installation`; no
  update or SWUP was installed.
- The extraction helper uses libarchive 2.8.4 options `0xE7` (no
  `SECURE_SYMLINKS` or `SECURE_NODOTDOT`) and filters by entry pathname but not
  entry type. The entry names remain regex-valid; the escape is the
  symlink/hardlink construction, not path traversal.
- The final payload for `/var/opt/firewall/switch` (`04 86`) was built and
  replayed against the exact 2.8.4 source with the target's libarchive
  configuration. Its car test and the field-mode transition were completed on
  2027-01-02 (below). A cable-free interactive shell is still open; the later
  USB channel is a batch command runner.
- Added a sanitized generator and tests:
  `tools/build_kisu_overwrite.py` and
  `tests/test_build_kisu_overwrite.py`. Raw DLT, real payloads and
  vehicle-specific evidence remain private and Git-ignored. Details:
  [kisu-root-file-write-2027-01-01.md](kisu-root-file-write-2027-01-01.md).

## 2027-01-02 — USB root command runner, recovery and clean field-mode install

- A udev rule overwritten through KISU in the existing
  `/etc/udev/rules.d/96-ethDLink.rules` launched a detached root handler on
  block-device add. The handler waited for the stick mount and executed
  `en1-run.sh` as root. A real remove/reinsert cycle and a reboot produced
  `uid=0(root)` output on the stick.
- After the original `08 24` switch was restored, the runner still worked in
  field mode with OBD SSH and DLT closed. A one-shot `restore-debug` marker
  caused it to write `04 86`, consume the marker and reboot; OBD root SSH and
  DLT returned.
- KISU's switch package was tested from field mode: after two Update selections
  and a manual restart the switch read `04 86` and the head unit was in debug
  mode. The boot history showed `08 24` then `04 86`.
- The original 581-byte 96 rule was restored and the car returned to field mode.
  KISU installed the hook from that field-mode start; after one manual restart
  it ran a stick script as root. The car was returned to field mode. The
  installed rule matched the known hook payload and the original backup was
  unchanged.
- Observed limit: in the rule-install tests the first Update selection left
  only the SWIP symlink; a second selection wrote the target. The switch
  package was run with two selections. KISU then aborted at XML/schema
  validation without rebooting. Activation needed a manual head-unit restart.
  Cold-power persistence and failed-write recovery remain untested.
- Raw payloads, vehicle-specific captures and live evidence remain private.

## 2027-01-02 — Test hook uninstalled and car returned to field mode

- The installed KISU udev hook was used one final time with the one-shot
  `restore-debug` branch to regain debug root.
- The original 581-byte `/etc/udev/rules.d/96-ethDLink.rules` was restored and
  matched the known backup. udev was reloaded, and no rule under
  `/etc/udev/rules.d`, `/lib/udev/rules.d` or `/run/udev/rules.d` referenced
  `en1-run.sh`.
- Test packages, the runner copy, proof files and switch-test files were
  removed from `/var/tmp`; only the unrelated system `seamlog` remained.
- The switch was set back to `08 24` and the head unit rebooted. Final field
  mode was confirmed with OBD SSH and DLT closed. The USB stick produced no new
  runner output during that boot, confirming the hook no longer executes, and
  its test files were removed on the Mac.
- Final car state: field mode, original 96 rule, no USB root hook, no test
  files or stick in the car, and OBD SSH/DLT closed.
