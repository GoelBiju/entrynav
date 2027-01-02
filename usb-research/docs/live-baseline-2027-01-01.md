# Live baseline: EntryNav1 KISU and USB state

**Date:** 2027-01-01
**Unit:** owner-authorised first-generation EntryNav1, software `130.026.001`,
BTLD `00001ABA`, CAFD `00000DED`
**Scope:** read-only inspection over root SSH. No USB mass-storage device was
inserted, no payload was run and no head-unit file was modified for this
baseline.

## Why this matters

The KISU binaries and configuration were previously recovered from the
matching PSdZData containers. Comparing them with the live root filesystem
confirms that the static analysis applies to the exact unit rather than only
to the update archive.

## Host and filesystem

- Linux `3.1.10-WR3.0.2ax_standard`, `armv7l`.
- Root filesystem is `ubi0:ev_fs`, mounted read-write for this debug boot.
- `/var` is a separate writable ext4 filesystem on `/dev/mmcblk0p1`.
- `/aufs/kisu` is the `130.026.001` KISU partition on `/dev/mmcblk0p5`,
  mounted read-only with `nosuid,nodev`.
- `/opt` and `/aufs/opt` are the read-only AppFS.
- `/media` is a small tmpfs mount point for removable media.
- `/tmp` is a tmpfs of approximately 32 MB.

At baseline, `/aufs/kisu` contained only `lost+found`; the internal
`/aufs/kisu/swip` and `/aufs/kisu/install_area` paths were not present.
`/var/opt/kisu/download` and `/var/opt/kisu/log` were empty, and
`history.log` was zero bytes.

## Running services

The following processes were present and running with UID 0:

- `/opt/system/bin/kisuswagnt` — the KISU software agent;
- `/opt/system/bin/kisuswman` — the KISU software manager;
- `/opt/ceconn/bin/ceconn` — the connectivity/media connector;
- `/usr/sbin/sshd -D` — debug mode was active.

The systemd units run the KISU processes as root. `kisuswagnt` is restricted
to `CAP_DAC_OVERRIDE`, `CAP_CHOWN` and `CAP_FOWNER`; `kisuswman` has
`CAP_DAC_OVERRIDE`; `ceconn` has `CAP_SYS_ADMIN`, `CAP_DAC_OVERRIDE` and
`CAP_CHOWN`.

## Live KISU artifact hashes

Downloaded copies were placed only in the private lab area and hashed there.
They match the hashes in the [entrynav-research KISU assessment](../../docs/kisu-update-feasibility-2026-12-30.md).

| Component | Size | SHA-256 |
|---|---:|---|
| `kisuswagnt` | 1,217,956 | `98882ad472973ca2f629944108e2cafebca985f3ae4d1deebc121b51b9fea2d9` |
| `kisuswman` | 310,164 | `ea5f161709c519d624d6f889018c9a8c3a97497c096b91c34507be454b09bc00` |
| `kisurecovery` | 117,248 | `65487bc115471682b6a070e0dd694b281aa29f66ab74d47fd9f857759d926a22` |
| `kisuconf.ini` | 1,818 | `c1f9d309702d44c9ec0eed042a7510145dab826b75f572a66b9e284be019a22f` |
| `SWIP_0_3_6.xsd` | 25,143 | `2683debf248f9b38096514d62b1552524173dc187f1a576e6bf0defc6f254b09` |
| `libarchive.so.2.8.4` | — | `e95facdefb30327213410b12254d3a83d320ea09fd6a5207af29a0d7fb4c3888` |

The live `kisuconf.ini` confirms:

```ini
[SIGNVERIFYOPTION]:1
```

Its own comment says option `2` uses SHA-1 and bypasses SWUP signature
verification. The file is on the read-only AppFS, so changing it is not a
standalone USB bypass.

## USB state at baseline

There was no `/dev/sd*` device and no USB mass-storage mount. The visible USB
devices were the internal hub and a Peiker TCB; `/media` was empty.

The kernel has the needed storage support available:

- `usb-storage`, `vfat`, `fat`, `hfs` and `hfsplus` module files exist under
  `/lib/modules/3.1.10-WR3.0.2ax_standard`;
- `sd_mod`, `scsi_mod`, `ehci_hcd` and `usbnet` were loaded;
- `asix` was loaded, although no external USB-Ethernet adapter was present.

The `ceconn` udev rule does not mount storage itself; its comments say the
mount is performed manually from inside CEConn. Both `platform.conf` and
`custom.conf` set `MOUNT_READONLY=YES`.

## KISU trigger evidence in the live binary

`kisuswagnt` is an ARM EABI5, stripped, dynamically linked ELF. It links
libarchive, libxml2, libcrypto and D-Bus libraries. Relevant strings in this
exact binary include:

```text
Check if mount point has changed or on startup if USB has been connected
Mount point has changed or on startup USB has been attached
Checking if Update Software Menu option has been selected
Update Software Menu option selected, Starting SWPC validation
Appropriate Menu option has not been selected
No valid update available in connected USB
No USB device attached with proper update
```

Static disassembly of the function at `0x30bbc` shows a mount/startup event
path, a check against a PSM-style state object, and a one-time flag before the
menu-selected scan is started. The nearby log strings make the intended
sequence clear:

```text
USB mount change or startup USB attach
→ check current state
→ if the Software Update menu state is selected, begin SWPC validation
→ otherwise log that the appropriate menu option is not selected
```

The exact enum mapping and the full set of conditions that set that state have
not been proven. This is consistent with the on-car report that USB insertion
alone did not cause a SWIP on the USB root to be scanned.

## D-Bus observation

The system bus contained:

```text
com.magnetimarelli.ENTRYNAV.KISU.SWUPAGT
com.magnetimarelli.ENTRYNAV.KISU.SWUPMAN
com.magnetimarelli.EntryNav.CEConn
```

Read-only introspection exposed PSM and diagnostic/rollback interfaces on the
KISU services. It did not expose an obvious public method for starting a USB
scan. No D-Bus state-changing calls were made.

## DLT observation

The debug firewall exposed TCP 3490. A passive capture showed normal system
logs, including the KISU watchdog heartbeat, but no USB scan events because no
USB mass-storage device was attached during the baseline. DLT remains the
primary observation channel for the next stage.

## Open questions

1. **Answered (partial):** a clean FAT32 stick produced a CEConn mount and media
   indexing, but no KISU "appropriate menu" message at the observed log level;
   KISU emitted only heartbeats until Update was selected. See the
   [trigger test](clean-usb-trigger-test-2027-01-01.md).
2. **Answered:** opening the Software Update screen alone did not scan.
   Selecting the **Update** action did start KISU detection and a scan of the
   mounted USB path.
3. Which exact entry names does the scanner put into its extraction filter?
4. Does extraction occur before signature rejection for a namespace-correct,
   unsigned SWIP?
5. **Resolved for this build:** the mounted USB path was the scan target after
   selecting Update. The earlier on-car report may reflect a different menu
   state or file layout.
