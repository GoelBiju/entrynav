# KISU update path: pre-verification extraction assessment (130.026.001)

**Date:** 2026-12-30 (external observation and live USB verification added
2027-01-01; field-mode runner, recovery and clean-install verification added
2027-01-02)
**Status:** static analysis of the exact AppFS/EVFS binaries, followed by a live
root-level overwrite on the project car. The harmless marker test and final
payload are recorded in the separate
[USB research repository](https://github.com/entrynav-dev/entrynav1-usb-research/blob/main/docs/kisu-root-file-write-2027-01-01.md).
The extracted binaries and raw vehicle evidence remain in ignored private
storage.

## Bottom line

The exact KISU software agent contains a **root-owned archive-extraction path
with unsafe destination handling**. During a scan for update packages it creates
`/tmp/kisu/control_command_chk/`, calls an extraction routine, and reads the
SWIP manifest to inspect its `ctrlcommand` element. That routine:

- uses **libarchive 2.8.4**;
- sets `archive_write_disk_set_options(0xE7)`;
- constructs the destination from a fixed prefix plus the **raw archive entry
  pathname**;
- omits both `ARCHIVE_EXTRACT_SECURE_NODOTDOT` and
  `ARCHIVE_EXTRACT_SECURE_SYMLINKS`.

The service runs as root with `CAP_DAC_OVERRIDE`. If an attacker-controlled
entry can pass the scanner's entry-name filter, this is a credible
**arbitrary-file-write-as-root** primitive reachable from the update scan,
before any signature acceptance is visible in that call chain. If a suitable
persistent target can be written, it could bypass the kernel-exploit and
EVFS-flash paths entirely.

**Live resolution (2027-01-01):** the write is now demonstrated. On the project
car, a PAX `UPDxxxxx.bin` with two regex-valid SWIP entries reached KISU's SWIP
signature stage. A symlink entry and a hardlink-with-data entry (different SWE
IDs) caused libarchive 2.8.4, under options `0xE7`, to replace an existing
root-owned `/var/tmp` marker. The placeholder SWIPs then failed XML/schema
validation and KISU recorded `Aborting installation`; no update or SWUP was
installed. The test was
observed while the car was deliberately in debug mode from the earlier EVFS
work. On 2027-01-02 a KISU-delivered udev rule survived a reboot and provided a
batch all-USB root command runner; after the original switch was restored, the
installed runner was verified in field mode with OBD SSH/DLT closed. A USB
restore-debug branch and a KISU debug-switch payload then returned debug mode
from field mode. With the original 96 rule in place, KISU installed the hook
again from field mode and it ran a stick script as root after one manual
restart. The hook was subsequently removed and the original 96 rule restored.
See the public
[KISU root file-write report](https://github.com/entrynav-dev/entrynav1-usb-research/blob/main/docs/kisu-root-file-write-2027-01-01.md).

**Test-package limits (2027-01-02):** in the rule-install test, KISU's
signature stage ran twice. The first **Update** selection left only the SWIP
symlink; a second selection processed both entries and wrote the target. KISU
then failed XML/schema validation and recorded `Aborting installation`. It
did not reboot. The new udev rule and switch state were active only after a
manual head-unit restart.

A second, potentially stronger primitive exists in the EVFS recovery program:
`/sbin/kisurecovery` runs as root and contains explicit script-invocation code
using `/usr/bin/timeout -t 120 /bin/sh` and the `system()` library call. The
exact inputs that select those scripts have not been traced. A write into its
trusted staging/log area would therefore be another route to root if one can be
constructed.

## External on-car observation and live resolution

Xander's newest README reports two live DLT sessions in which a USB stick
mounted but a SWIP on its root was not scanned. The report attributes this to
KISU using the internal `/aufs/kisu/swip` path and says the USB mount was not
mapped into its namespace. It also gives `bmw.com/2008/spc.data.swip` as the
required SWIP XML namespace, after a hand-built manifest using a
`magnetimarelli.com/...` namespace was rejected, and restates the SHA-256/RSA
signature requirement. No filtered DLT extract, mount trace or manifest is
linked.

This initially conflicted with the USB scan entry points recovered from
`kisuswagnt` below. A live test on the project car on 2027-01-01 resolved the
scan-location question: after inserting a clean FAT32 stick and selecting the
**Update** action, KISU logged `mount location: /media/<volume>`, entered
detection, ran `ThreadScanDirectoryByFilter`, found zero SWE names and
reported no valid update. KISU therefore scans the mounted USB path in this
exact build. The previous USB-root negative may reflect a different menu
state or file layout; no raw log from that session was available.

The namespace detail (`bmw.com/2008/spc.data.swip`) remains useful test input.
No SWIP/SWUP was present on the clean stick, `/tmp/kisu` stayed empty, and
the extraction/control-command branch remains untested. See the
[on-car update review](xander-on-car-update-2027-01-01.md) and
[USB research test record](https://github.com/entrynav-dev/entrynav1-usb-research).

## Exact components recovered

The selective F30 EntryNav1 PSdZData v4.63.11 subset contains these binaries in
the AppFS (`SWFL 00002466`) and EVFS (`SWFL 00002465`) containers.

| Component | Location | SHA-256 | Purpose |
|---|---|---|---|
| `kisuswagnt` | `/opt/system/bin/kisuswagnt` | `98882ad472973ca2f629944108e2cafebca985f3ae4d1deebc121b51b9fea2d9` | KISU software agent: USB scan, package extraction, signature/hash states, installation orchestration |
| `kisuswman` | `/opt/system/bin/kisuswman` | `ea5f161709c519d624d6f889018c9a8c3a97497c096b91c34507be454b09bc00` | KISU software manager/HMI bridge |
| `kisurecovery` | `/sbin/kisurecovery` | `65487bc115471682b6a070e0dd694b281aa29f66ab74d47fd9f857759d926a22` | Root session and I-Step recovery, overlay selection, script execution |
| `kisuconf.ini` | `/opt/system/etc/kisu/kisuconf.ini` | `c1f9d309702d44c9ec0eed042a7510145dab826b75f572a66b9e284be019a22f` | KISU verification mode and stub configuration |
| `SWIP_0_3_6.xsd` | `/opt/system/etc/kisu/SWIP_0_3_6.xsd` | `2683debf248f9b38096514d62b1552524173dc187f1a576e6bf0defc6f254b09` | SWIP manifest schema, including `ctrlcommand` |
| libarchive | `/usr/lib/libarchive.so.2.8.4` | — | Archive reader/writer used by the agent |

The systemd units are explicit about privilege:

- `kisuswagnt.service` starts `/opt/system/bin/kisuswagnt` as `User=root` with
  `CAP_DAC_OVERRIDE`, `CAP_CHOWN` and `CAP_FOWNER`.
- `kisuswman.service` starts `/opt/system/bin/kisuswman` as `User=root` with
  `CAP_DAC_OVERRIDE`.
- `kisu-isteprestore.service` and `kisu-sessrollback.service` start
  `/sbin/kisurecovery 2` and `/sbin/kisurecovery 1`, respectively, as
  `User=root`.

The manager is built with `UMask=0077`; the agent's service unit deliberately
does not set a restrictive `UMask` (the unit comments out the field). The
extraction helper also requests ownership and permission restoration.

## Update format and scan path

The filesystem and binary identifiers narrow the earlier SWPC/SWUP terminology
gap:

- The KISU XSD calls the outer structure the **SWUP Package Container
  (SWPC)** and the contained packages SWUPs.
- The agent scans mounted USB storage for names matching
  `upd[0-9]{5}.bin` and `swup_[0-9a-f]{8}_[0-9]{3}_[0-9]{3}_[0-9]{3}.bin`.
  It also recognises `swip_[0-9a-f]{8}_[0-9]{3}_[0-9]{3}_[0-9]{3}.xml`.
- The update can be presented as a combined container or as extracted SWIP/SWUP
  files. The scanner's libarchive support accepts all archive formats and
  compression methods; it is not restricted to one extension or tar format.
- The XSD describes an optional `ctrlcommand` element with values `install`,
  `undo`, `reset` or empty. It is a **special command carried in the SWIP
  manifest**, not a UDS service or an external control command. The server's
  "control command" strings refer to this manifest field.

This resolves the public discussion's "SWPC" naming confusion: SWPC is the
package container, not a different transport. The real question is not what
acronym was used but whether the container is parsed before it is authenticated.

## The exact unsafe extraction path

The relevant call chain in `kisuswagnt` is:

1. `ScanMntPointAndCtrlCmd` (function at `.text` offset `0x6a660`) scans a
   candidate mount point for SWPC/SWIP/SWUP content.
2. It calls `ControlCommandCheck` (`.text` offset `0x69760`) for the manifest.
3. That function discovers the SWIP names, creates
   `/tmp/kisu/control_command_chk/`, and calls the extraction helper at
   `0x73dec` (arguments include a destination string and a vector of entry
   names).
4. The helper builds a filtered extraction using the function at
   `0x920d4`.
5. The low-level routine calls `archive_write_disk_new()` and
   `archive_write_disk_set_options(0xE7)`, iterates archive entries with
   `archive_read_next_header()`, compares each raw pathname against the
   supplied filter vector, constructs a new pathname from a prefix plus a
   separator plus the archive's raw `archive_entry_pathname()`, calls
   `archive_entry_set_pathname()`, and passes the entry to
   `archive_write_header()`.

The exact-path code is visible, for example, at `0x92390`–`0x92408`:
`archive_entry_pathname()` is taken directly, concatenated after a destination
prefix, assigned back with `archive_entry_set_pathname()`, and then written.
No normalisation, canonical-path check or rejection of `..` is present at that
layer.

### What `0xE7` means

The delivered `libarchive.so.2.8.4` and upstream 2.8.4 definitions give:

| Bit | Flag | In `0xE7`? |
|---|---|---|
| `0x0001` | `ARCHIVE_EXTRACT_OWNER` | yes |
| `0x0002` | `ARCHIVE_EXTRACT_PERM` | yes |
| `0x0004` | `ARCHIVE_EXTRACT_TIME` | yes |
| `0x0008` | `ARCHIVE_EXTRACT_NO_OVERWRITE` | no |
| `0x0010` | `ARCHIVE_EXTRACT_UNLINK` | no |
| `0x0020` | `ARCHIVE_EXTRACT_ACL` | yes |
| `0x0040` | `ARCHIVE_EXTRACT_FFLAGS` | yes |
| `0x0080` | `ARCHIVE_EXTRACT_XATTR` | yes |
| `0x0100` | `ARCHIVE_EXTRACT_SECURE_SYMLINKS` | **no** |
| `0x0200` | `ARCHIVE_EXTRACT_SECURE_NODOTDOT` | **no** |

Version 2.8.4's own header comments say `SECURE_NODOTDOT` must be requested to
"reject entries with '..' as path elements" and that without the symlink flag
the extractor does not guard against paths redirected by symlinks. There is no
separate absolute-path flag in this libarchive generation; the application
itself replaces the pathname with its prefixed construction. The write helper
also leaves parent-directory auto-creation enabled because `NO_AUTODIR` is not
set.

Because `OWNER` is enabled, root can restore archive-specified ownership and
mode through the extraction. The service already has `CAP_DAC_OVERRIDE`.

### Name filter, resolved (2027-01-01)

The low-level extraction is not indiscriminate. At `0x9230c`–`0x92368` it
loops over a vector of names and compares each with the archive entry's raw
pathname; only matching entries proceed. The candidates are archive entry
names discovered by the SWIP scanner. The scanner regexes are compiled with
flags `0xB`; on the target's glibc 2.15 that is
`REG_EXTENDED|REG_ICASE|REG_NOSUB`, without `REG_NEWLINE`. The SWIP pattern is
anchored and admits only the expected filename characters, so a `../` pathname
does not pass.

The extractor's weakness is instead **entry type confusion**: it tests the raw
pathname but not the tar entry type. KISU's signature stage collects one latest
SWIP version per 8-hex SWE ID and extracts the selected entries into
`/tmp/kisu/` before validating their signatures. A PAX hardlink entry with a
non-zero data size is honoured by libarchive 2.8.4. The working chain used:

1. a SWIP-named symlink pointing to an existing target file; and
2. a SWIP-named hardlink-with-data, with a different SWE ID, whose link target
   is the first entry's extracted path.

Libarchive created the hardlink to the symlink inode and then opened it for
truncate/write, following the symlink and replacing the target. A dummy
SWUP-named entry was needed to pass the earlier package gate. No traversal
pathname was needed.

## Signature ordering: live extraction confirmed

The normal signed-update gate is real. `kisuconf.ini` sets
`[SIGNVERIFYOPTION]:1` (SHA-256), and its own comment says option `2` uses
SHA-1 and bypasses SWUP signature verification. The file is on the read-only
AppFS, so changing it requires an existing write primitive or flash access. The
SGBD error model and the agent strings contain distinct SWIP signature, SWUP
hash and SWUP signature states.

The suspicious point is ordering:

- The scan/control-command functions call the libarchive extraction helper and
  then parse the SWIP XML/schema to inspect `ctrlcommand`.
- The agent's SWIP signature helpers are in separate functions. In particular
  `GetSwipSignatures` is reached from a different call site, and the A&S
  completion handler (which logs "SWIP Signature verification Complete" and
  "SWUP Signature verification Complete") is a callback outside this extraction
  chain.
- The SWIP XSD itself says, in its `spcData/description` annotation, that the
  update description is read if a valid signature was found and the user is
  then asked to confirm or cancel. That is the intended gate. The extraction
  needed to inspect the XML happens before the user-facing description stage.

The static evidence pointed to package contents being extracted before signature
acceptance. The 2027-01-01 live run confirmed the signature-stage ordering: DLT
showed `Read Packages for SWIP signature`, the SWIP list processing, the
extracted files and then `Aborting installation`, while the marker file had
already been replaced as root. The extraction path is therefore exploitable
before the placeholder SWIPs fail XML/schema validation.

The likely trigger is the KISU agent's SWPC validation path, not plain mounting
of a USB stick. The agent has explicit logs for checking whether the user
selected the software-update menu and for processing USB attachment/startup
state. In practical terms, the trigger was selecting **Update** in the Software
Update menu.

## What the write is worth

The live test showed that the agent writes files as root outside its sticky
`/tmp` directory. The project already knows that persistent debug/SSH state is
controlled from `/var`, which is a writable ext4 mount
(`rw,noexec,nosuid,nodev`). The live mount check also shows the root UBIFS is
mounted `rw`, while the AppFS under `/opt` is read-only and covered by a
non-enforcing integrity detector. A persistent firewall or debug state file,
or the KISU recovery staging directory, would be a substantially simpler end
state than a kernel ROP chain.

The recovery program is a particularly important second stage. Its exact
binary contains:

- `C_KISU_SwagntPkgUpdateBase` and the staging paths
  `/aufs/kisu/install_area` and `/aufs/kisu/active_area`;
- the string `/usr/bin/timeout -t 120 /bin/sh ` and `ExecuteScript` success and
  failure messages;
- imports of `system()`, `popen()`, `scandir()`, `cp -prfl`, `cp -prf`, and
  `do_mount_overlay`;
- code that writes `do_mount_overlay`, which makes the root boot unit
  `aufs-mounting.service` select `active_area` as part of the `/opt` overlay.

A write into the staged/active area followed by the correct session or I-Step
recovery condition could therefore lead to root execution at boot. Whether a
particular path is writable while the agent is scanning, and how the recovery
condition is triggered, are unresolved. The project's existing FIS analysis is
relevant: FIS detects integrity changes but has not been shown to enforce them
before execution, and it does not cover `/system/bin/*` or
`/opt/system/etc/*`.

## What PSdZData does and does not supply

PSdZData v4.63.11 is valuable here because it supplies the exact KISU binaries,
the XSD, the config and the surrounding services. It does **not** contain:

- a SWPC/UPD update container;
- a SWUP package or SWIP manifest;
- a valid package-signing private key.

The tree contains `kiswb/F020/KIS.data` (566 MB) and `KIS.script`, but these are
an HSQLDB software-catalogue database and schema used by BMW/E-Sys software
management, not an update payload. `extLibs/kis.jar` is likewise software-
management logic, not the on-device KISU update agent. No `*.swup`, `*.swip`,
`upd*.bin` or KISU package was found in the local PSdZData subset. The L3 and
coding keys recovered elsewhere are not evidence of update-signing capability.

Consequently PSdZData lets us inspect and model the verifier; it does not make
a signed modified update, nor is a signature required for this candidate path
if extraction truly precedes verification. Only a legitimate owner update
package would be useful as a format sample, and it should remain private.

## Recommended next steps

1. **Validate cold-power persistence and final health checks.** The original
   `08 24` switch was restored through the debug root shell on 2027-01-02 and
   the resulting field mode verified. A USB `restore-debug` branch and a KISU
   payload then restored debug mode; the car was returned to field mode after
   the final test. The test hook was subsequently removed and the original 96
   rule restored. Controlled cold-power persistence, final CheckMemory and
   failed-flash recovery remain untested.
2. **Harden the no-extra-hardware shell transport.** An existing udev rule
   overwritten through KISU was demonstrated on 2027-01-02 as an all-USB batch
   root command runner: it survived a reboot and executed a script from a
   FAT32 stick as root. After the original 96 rule was restored, the car was
   booted into field mode and KISU installed the hook again; it ran a stick
   script as root after one manual restart. The abort-only package needed two
   **Update** selections. Remaining work is reliability/cleanup and hardening
   the runner; it is not an interactive PTY. The built-in `uap0` Wi-Fi AP was tested
   again with an explicit AP MAC and remained invisible; it is antenna-dependent
   and was closed for this car. Any change needs reversible tests with a backup
   of every modified file.
3. **Do not pursue new kernel drivers first.** The shipped kernel already has
   ASIX, CDC ECM, CDC NCM and SMSC95xx USB-network support. Broadening udev
   matching to existing driver aliases is lower risk than porting new kernel
   modules to Linux 3.1.10. An ASIX AX88772B was confirmed to enumerate as
   `usbDLink0` with `192.168.0.2/24`, but needs a normal Ethernet patch cable;
   it is a development transport, not the preferred final UX.
4. **Keep the HFS+ track parked.** KISU has now produced a live userspace root
   file write that does not depend on UART or kernel-symbol work.

## References

- [Libarchive 2.8.4 `archive.h`](https://github.com/libarchive/libarchive/blob/v2.8.4/libarchive/archive.h)
  for the extraction flags.
- The exact `SWIP_0_3_6.xsd`, `kisuswagnt`, `kisuswman`, `kisurecovery`,
  `kisuconf.ini` and `libarchive.so.2.8.4` extracted from the matching PSdZData
  containers.
- The public EntryNav analysis that first flagged the control-command extraction
  path and the recovery script invocation:
  [issue #1 discussion](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1).
- [Attack-vector assessment](attack-vectors.md) and
  [experiment register](experiment-register.md) for the existing KISU tests.
