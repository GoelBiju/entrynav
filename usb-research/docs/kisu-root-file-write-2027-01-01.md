# KISU USB root file-write exploit — 2027-01-01

**Status (updated 2027-01-02):** the USB-only package path has crossed from a
static candidate to a live **root-level overwrite of an existing file**. On the
project car, a PAX tar carried on a FAT32 USB stick was processed by KISU and
overwrote a root-owned `/var/tmp` marker. No update, SWUP or code from the
package was installed; KISU aborted after the extracted SWIP placeholders failed
XML/schema validation.

The first observation was made while the unit was in the deliberate debug mode
from the separate EVFS work. On 2027-01-02 the same primitive was used to write
the debug switch from field mode and, in a clean field-mode test after the
original 96 udev rule was restored, to install a udev hook that ran a stick
script as root. The test hook was subsequently removed and the original 96
rule restored. A never-modified factory unit, cold-power persistence and
failed-write recovery remain untested. A no-cable interactive shell is still
not built.

This is owner-authorised research on a single vehicle. The payload in this
repository is a research primitive and is not a signed BMW update.

## What was proven

Target and payload were deliberately harmless:

```text
target:  /var/tmp/entrynav-kisu-probe-7f3a
before:  32 bytes, ORIGINAL-BEFORE-KISU-PROBE-7f3a\n
after:   38 bytes, KISU-SIGNATURE-PAX-PROBE-SUCCESS-7f3a\n
```

KISU runs as root. DLT recorded the package being read for SWIP signatures and
then recorded `Aborting installation`; the target content was nevertheless
replaced. That is an arbitrary write of attacker-supplied bytes to an
**existing, writable file** outside the temporary extraction directory.

The raw DLT, payload binaries and vehicle-specific logs stay in private,
Git-ignored storage. The public record uses sanitized messages only.

## Why earlier USB tests were negative

1. **A loose SWIP is ignored.** The Update action makes KISU scan the mounted
   USB path, but it first looks for an archive whose name matches
   `upd[0-9]{5}.bin`. A standalone `SWIP_*.xml` at the USB root is not a
   package to this flow.
2. **The name filter is anchored.** KISU compiles its SWIP regex with glibc
   flags `0xB`. On the target that is
   `REG_EXTENDED|REG_ICASE|REG_NOSUB`, not `REG_NEWLINE`. A name containing
   extra path components or newlines does not become a SWIP name. (Testing on
   macOS with the host's numeric constants initially suggested the opposite;
   the live target rejected it.)
3. **The control-command path selects one image per SWE ID.** A package with
   two versions of the same 8-hex-digit SWE ID has the newest version selected.
   If the selected entry is a dependent hardlink, its symlink partner is not
   present.
4. **A SWUP-named entry is required for the package gate.** With SWIP names
   only, KISU reports that the package has no valid SWUP and does not reach the
   later signature-extraction flow.

## Accepted package shape

The working test used a PAX-format tar internally named `UPD99997.bin`. Its
members, in order, were:

| Entry | Type | Link target / body |
| --- | --- | --- |
| `SWIP_00001E40_130_017_033.xml` | symlink | `/var/tmp/entrynav-kisu-probe-7f3a` |
| `SWIP_00002450_130_017_034.xml` | hardlink with data | links to `/tmp/kisu/SWIP_00001E40_130_017_033.xml`; 38-byte marker body |
| `SWUP_0000ABCD_130_017_034.bin` | regular | 54-byte non-installable placeholder |

Both SWIP names satisfy the real filename pattern. Their 8-hex SWE IDs are
different, so the selection keeps both. The SWUP name only passes the package
gate; its contents are never a valid update.

The two stages are:

1. The control-command check sees more than one distinct SWIP and ignores the
   control command. The SWUP placeholder allows package evaluation to continue.
2. When the Update action reaches `Read Packages for SWIP signature`, the
   signature-stage collector selects and extracts the SWIP files into
   `/tmp/kisu/` **before** validating them.

The DLT record includes `Read Packages for SWIP signature`, `Reading SWIP
signatures`, entries for both SWIP names, and `Aborting installation`.

The successful capture contained two `Read Packages for SWIP signature` passes.
The first showed an earlier archive-writer warning and processed one SWIP
path; the second processed both SWIP paths, recorded XML/schema failures for
the placeholders, and then aborted. The marker was overwritten by the time it
was inspected after the second pass. The first pass's warning was not
instrumented further.

## The unsafe extraction

The relevant root-owned call chain in `kisuswagnt` is:

```text
fcn.00067dd8  (SWIP signature package processing)
  -> fcn.00075e34 (ExtractSWIPFromSWPC)
  -> worker at 0x74ccc
  -> fcn.00073dec
  -> fcn.000920d4
```

The low-level writer, with the delivered `libarchive 2.8.4`:

- iterates archive entries;
- matches entries by pathname only, with a vector derived from archive names;
- does not check the entry type in that filter;
- calls `archive_write_disk_set_options(0xE7)`;
- prepends the fixed destination `/tmp/kisu/` to the raw entry name.

`0xE7` includes owner, permission, time, ACL, fflags and xattr bits in 2.8.4,
but omits `ARCHIVE_EXTRACT_SECURE_SYMLINKS` and
`ARCHIVE_EXTRACT_SECURE_NODOTDOT`. The entry is therefore allowed to be a
symlink or a hardlink, and the rewrite does not reject it.

### The symlink + hardlink-with-data pair

The tar reader has a useful 2.8.4 behaviour: a `typeflag` `1` hardlink entry
with a non-zero data size is honoured only when the archive is identified as
PAX interchange. A plain ustar/GNU tar hardlink has its size forced to zero.
The working file is therefore generated in PAX format (with a global PAX
header).

Extraction processes the entries in archive order:

1. The first SWIP entry creates a symlink inside `/tmp/kisu/` that points to the
   target file.
2. The second SWIP entry asks libarchive to create a hardlink to that symlink
   path and then open the result with write/truncate to copy its body.
   On the target Linux kernel the hardlink is created to the symlink inode and
   the following open follows the symlink to the target. The target bytes are
   replaced.

The entry names themselves stay inside the SWIP regex; the escape comes from
the entry type and libarchive's handling of the hardlink target, not from a
`../` pathname.

The hardlink target is the exact extraction path of the first SWIP:

```text
/tmp/kisu/SWIP_00001E40_130_017_033.xml
```

This path was confirmed by the successful file replacement and by replaying the
archive against the exact 2.8.4 library with the target's libarchive
configuration (which does not import `lchmod`).

## What this does and does not give an attacker

It gives:

- a root-level overwrite of any **already-existing** file on a writable
  filesystem that KISU can open for writing;
- delivery through an ordinary FAT32 USB stick and the Software Update action;
- no dependency on an OBD ENET cable for the write itself.

It does **not yet** give:

- a live interactive shell, or SSH without some transport;
- a way to create an arbitrary new file through this primitive alone (the
  hardlink-data open does not use `O_CREAT`);
- a write through a target on a read-only filesystem;
- a tested never-modified factory unit, cold-boot persistence, or recovery
  from a failed write.

Field-mode operation, a warm-reboot debug transition and a clean field-mode
installation of the udev hook were demonstrated on the project car on
2027-01-02. The channel is a batch USB command runner.

Useful writable targets therefore need to be chosen carefully. The known
debug-state switch is:

```text
/var/opt/firewall/switch = 04 86
```

The final switch archive was run from field mode on 2027-01-02. KISU overwrote
`/var/opt/firewall/switch` with `04 86`; after a manual restart the head unit
returned in debug mode with SSH and DLT open. No update was installed.

## 2027-01-02 follow-up — USB command runner and clean field-mode install

- A udev rule in the existing `/etc/udev/rules.d/96-ethDLink.rules` was
  delivered through KISU. On a block-device add, the rule launches a detached
  handler that waits for the stick mount and runs `en1-run.sh` as root. A real
  remove/reinsert cycle and a reboot both produced `uid=0(root)` output on the
  stick.
- After restoring the original `08 24` switch, the runner still worked in field
  mode with OBD SSH and DLT closed. A one-shot `restore-debug` marker made it
  write `04 86`, consume the marker and reboot; OBD root and DLT returned.
- KISU's switch package wrote `04 86` from field mode. After two Update
  selections and a manual restart, the switch read `04 86` and the boot history
  showed `08 24` at the field boot and `04 86` at the debug boot.
- The original 581-byte `96-ethDLink.rules` was restored and the car was
  returned to field mode. KISU then installed the hook from that field-mode
  state. After one manual restart the hook ran a stick script as root. The
  installed rule matched the expected hook payload and the original backup was
  unchanged. The car was left in field mode.
- In the rule-install tests, the first Update selection left only the SWIP
  symlink; a second selection wrote the target. The switch package was run with
  two selections. KISU aborted at XML/schema validation without rebooting, so
  activation required a manual head-unit restart. The raw payloads,
  vehicle-specific captures and live evidence remain private.
- The test hook was subsequently removed from the car: the original 581-byte
  rule was restored, udev reloaded, test artifacts removed and the car left in
  field mode. The final field-mode boot produced no new stick output.

## Reproducer

The public research tool is:

```sh
python3 tools/build_kisu_overwrite.py \
  --target /var/tmp/example-existing-file \
  --payload-hex 414243 \
  --output UPD99996.bin
```

The target must already exist on the head unit. The tool writes one replacement
payload per archive. Its tests parse the generated tar independently and the
generated shape has been replayed against the exact libarchive 2.8.4 source in
a Linux environment configured like the head unit.

Do not use a signed BMW update package for this. The archive intentionally
causes KISU's SWIP validation to fail after extraction; it is not installable
and should not be tested on a vehicle you do not own.

## Next stages

The remaining problem is transport after root:

1. **USB-only command channel (hardware-free).** Use the same overwrite to
   change an existing boot-watched file (for example a udev rule) so that a
   later USB-stick insertion executes a root command file and writes output
   back to the same stick. This would be a batch root channel, not a live PTY.
2. **Built-in Wi-Fi (best UX if feasible).** The unit exposes an SDIO Wi-Fi
   device as `uap0`, with `uaputl` and a DHCP service for the AP. The current
   debug firewall only accepts DHCP/DNS on `uap0`. A boot-time hook that brings
   up an AP and permits SSH could provide a normal interactive shell with no
   extra hardware, but the AP/firewall setup is not yet validated.
3. **USB Ethernet (optional, not final UX).** An ASIX AX88772B adapter has
   enumerated on the car as `edimax_asix` / `usbDLink0` with `192.168.0.2/24`,
   but requires a standard Ethernet patch cable and a laptop Ethernet port.
   It is useful for development but not the preferred end-user chain.

The next controlled tests should keep the risk bounded: first validate a
non-network USB command runner or the built-in AP using the existing debug
shell for observation, with backups of any rootfs file that is changed and a
rollback path.
