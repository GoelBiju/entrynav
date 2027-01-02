# KISU USB delivery: staged test plan

This plan keeps the high-risk parts of the KISU route off the vehicle until
the trigger, extraction and persistence steps have been proven separately.

## Goal

Determine whether a USB stick can take a stock `130.026.001` EntryNav1 to a
root SSH state without an ENET flash, and identify the smallest persistent
change required.

The candidate end state is the existing debug switch:

```text
/var/opt/firewall/switch = 04 86
```

with the stock `debug_mode_manager` and a normal reboot. Writing that file
directly is an end goal, not the first test target.

## Progress — 2027-01-01

The clean-stick baseline passed:

- insertion mounted a clean FAT32 stick under `/media/` and produced no
  extraction;
- opening the Software Update screen alone was not enough;
- selecting **Update** made KISU scan the mounted USB mount, find zero SWE
  names and report no valid update.

Later package tests on 2027-01-01 established the working shape:

- a standalone SWIP XML on the USB root is ignored; the scan looks for an
  `UPDxxxxx.bin` container;
- a PAX tar with two SWIP-named entries (a symlink and a hardlink-with-data,
  distinct SWE IDs) plus a dummy SWUP-named placeholder reaches the
  `Read Packages for SWIP signature` stage;
- the signature-stage extractor replaced an existing root-owned `/var/tmp`
  marker through the symlink before the placeholder SWIPs failed XML/schema
  validation.

No update was installed. The final debug-switch test was completed on
2027-01-02. A cable-free interactive shell and the unmodified official-package
live test remain pending; static package-layout and filename-matching evidence
is in [official-upd-layout-2027-01-01.md](official-upd-layout-2027-01-01.md).
Follow the [trigger test](clean-usb-trigger-test-2027-01-01.md) for the clean
baseline. The stages below remain the original bench plan; the live result and
reproducer are in the
[KISU root file-write report](kisu-root-file-write-2027-01-01.md).

## Stage 0 — live baseline

Preconditions:

- spare or authorised unit with root access for observation;
- ENET and passive DLT available;
- full storage/partition backup and a tested restore;
- clean FAT32 USB stick with no update files;
- ignition stable.

Steps:

1. Capture DLT while idle.
2. Insert the clean stick into the armrest USB port.
3. Record the new block device, mount point and mount options.
4. Observe whether KISU logs "Mount point has changed..." and "Appropriate
   Menu option has not been selected" without the update menu open.
5. Open the Software Update menu with the stick still present.
6. Stop before selecting any install action.

Expected result: one of the two menu-state branches is captured. No modified
package is involved.

Stop conditions:

- unexpected update-verification or installation activity;
- a mount or service failure that cannot be cleared by removing the stick;
- no way to return the unit to a known state.

## Stage 1 — trigger with unmodified official packages

Use only official update files in a separate private working directory. Verify
their hash before copying. Do not alter them.

1. Confirm the unit is not in debug mode, or explicitly record that debug
   mode is active and that the test is only for trigger discovery.
2. Copy one unmodified official `UPD*.bin` package to the USB root with its
   original filename. The inspected packages use uppercase names; static
   analysis shows that the `SWPC` scan matches `upd#####.bin` case-insensitively
   and that the tar SWIP/SWUP validator uses `REG_ICASE`. Do not unpack or
   lowercase the package for this test. Validate it beforehand with
   `python3 tools/inspect_upd.py <package>`. This layout is still a static
   inference until the live run.
3. Insert it and open the Software Update menu.
4. Capture DLT, process state and mount behaviour.
5. Decline or avoid any install prompt.

The purpose is to establish what the KISU agent logs and does with a baseline
it was designed to process, not to install an update.

## Stage 2 — isolated extraction harness

This stage uses the exact binaries but no head unit.

1. Build a disposable ARMv7 environment with the matching glibc and libraries.
2. Run the extraction path against a normal archive and verify a marker under
   a dedicated lab directory.
3. Test a `../` entry, an absolute-looking entry and a symlink-plus-file pair,
   one at a time.
4. Record which entries enter the filter vector and which are written.
5. Confirm whether a signature failure occurs only after the write.

Do not run the harness as root on the host or against any real unit path.

Stop if the filter rejects all path-bearing entries or if extraction only
occurs after successful signature verification.

## Stage 3 — harmless persistence marker

Only proceed after Stages 0–2 pass and the complete unit backup/restore has
been tested.

1. Choose a new marker path outside `/tmp` but inside a disposable lab area.
2. Trigger the package on the bench.
3. Verify the marker's ownership, contents and persistence across reboot.
4. Capture which process wrote it and when.

Do not use `/var/opt/firewall/switch`, `/coding`, EVFS or KISU state as the
first target.

## Stage 4 — debug-switch candidate

Only after a root-owned marker write is proven on the bench.

1. Capture the original switch bytes and permissions.
2. Use the extraction primitive to write only the two-byte candidate value.
3. Verify the write before reboot.
4. Reboot and capture debug/SSH state and DLT.
5. Demonstrate reversal by restoring the original switch and confirming SSH
   closes.

Required guardrails:

- full-unit backup taken immediately before the test;
- stable power and a spare unit;
- documented recovery if SSH or the HMI does not return;
- no vehicle test until this passes on the spare.

## Stage 5 — clean-stock delivery test

Restore the spare completely to the original stock state, including the
original EVFS and the original switch. Confirm there is no debug access.

Then repeat the complete USB-only sequence with no ENET flash and no prior
root shell:

```text
stock unit → insert stick → update menu → extraction → switch write
→ reboot → debug SSH
```

The result must be reproducible from clean stock, with the exact package and
binary hashes recorded.

## Stage 6 — no-ENET access

Debug mode enables SSH, but a network path is still needed for a shell.

On the bench, test whether a supported USB-Ethernet adapter gives direct SSH
access from the armrest port without the OBD ENET cable. Record the adapter
identity, driver binding, address, route and firewall result.

If supported USB-Ethernet does not work, the USB-delivered unlock still needs
a separate access method. Do not describe it as a complete no-ENET solution.

## Evidence to record

- exact firmware, binary, library and package hashes;
- USB stick filesystem, label and full file list;
- DLT logs around insertion, menu selection and reboot;
- mount table and KISU process state;
- every extracted entry name and whether it survived the filter;
- marker/switch path, bytes, mode, owner and writer;
- final SVK/coding/F101 state after any persistence change;
- recovery result and checksum comparison;
- a clear distinction between offline, bench and stock-state results.

Raw logs, backups and firmware stay private. Publish only sanitized findings,
hashes and reproduction details.
