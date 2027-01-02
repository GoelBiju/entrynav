# Clean-FAT32 USB insertion and KISU trigger test — 2027-01-01

This was the first live test with a removable USB mass-storage device on the
project's `130.026.001` car. The unit had root SSH and debug mode enabled. The
stick was freshly FAT32-formatted and contained only macOS filesystem metadata;
it had no update package, SWIP manifest or SWUP payload.

No installation action was selected. The test only opened the Software Update
controls and selected the **Update** action to see what KISU does.

## Hardware and mount result

- Device: `/dev/sda1` (removable SanDisk Ultra, serial omitted).
- Filesystem: `vfat`.
- Mount point: `/media/<volume-uuid>`.
- Mount options reported by the kernel:

```text
rw,nosuid,noexec,noatime,uid=2017,gid=2017,
fmask=0002,dmask=0002,allow_utime=0020,
codepage=cp437,iocharset=iso8859-1,shortname=winnt,
utf8,errors=remount-ro
```

The device mounted cleanly and the media stack indexed it. The mount was
performed by CEConn's `C_MassStorageDeviceWorker`, not by KISU or the debug
manager. The DLT stream contained:

```text
Parsed UDEV message OK {... device_node:'/dev/sda1', fstype:'vfat', ...}
Mount configuration {'coding_ro': 'false', ... 'flag':'1034', ...}
Mounting {... 'fsType':'vfat', 'flag':'1034', ...}
Successfully mounted {...}
```

Flag `1034` (`0x40A`) contains `MS_NOSUID`, `MS_NOEXEC` and `MS_NOATIME`, but
**not** `MS_RDONLY`. This matches the live `rw` mount.

## Read-write finding

Both `/opt/ceconn/etc/platform.conf` and `/opt/ceconn/etc/custom.conf` contain
`MOUNT_READONLY=YES`, yet the observed mount is read-write. The DLT worker log
records `coding_ro:false`.

Static inspection of `/opt/ceconn/bin/ceconn` shows why the config line is not
sufficient:

- `C_Configuration::IsMountReadonly()` first checks
  `C_ConfFile::IsCustomEnvironment()`.
- In the non-custom branch it reads `MOUNT_READONLY` and logs
  `Readonly option as retrieved from the Configuration`.
- In the custom branch it queries a coding/runtime value and logs
  `READ-ONLY ENABLED` or `READ-ONLY DISABLED`.

The live `coding_ro:false` is the effective runtime decision. The vehicle
coding had been restored from its pre-flash backup, and the F101 response and
six `/coding` files match that backup. No EVFS, debug-manager, firewall or SSH
code path was observed changing the CEConn mount flag. The evidence therefore
points to a coding/config-derived read-write mount, not a side effect of the
EVFS patch or debug mode. To prove historical field-mode behaviour, a
dedicated before/after field-state comparison would still be needed.

Security consequence: do not assume removable filesystems are mounted
read-only. This also invalidates the earlier HFS+ assumption that
`hfsplus_rename_cat()` is unreachable because the stock mount is read-only.
HFS+ remains untested and should not be tried on the car.

## Trigger result

### Insertion with no update action

KISU saw the mount but did not scan for update packages. No `/tmp/kisu` files
appeared, and `/var/opt/kisu/log/history.log` stayed empty. DLT showed only
KISU heartbeats.

### Entering the Software Update screen

The iDrive screen offered:

```text
Show current version
Update
Restore
```

Opening that screen without selecting an action did not produce a KISU scan.

### Selecting Update

Selecting **Update** caused KISU to leave idle/detection and scan the mounted
USB path. The captured DLT sequence was:

```text
Acting on KISU_STATE_USB_SELECTED/KISU_STATE_AUTO_INSTALL state change request
mount location:
/media/<volume-uuid>
Change the Agent State to detection state
Read Packages for SWIP signature:
Reading SWIP signatures
SWUP_ERROR
***In SWUPS_Idle state and SWUPM_USB mode***
ENTER GetSweNamess
ENTER ThreadScanDirectoryByFilter
Scan successful
No Valid updated in the USB medium
Finished ReadPackages:
Aborting installation
```

The SWE-name filter count was zero. KISU returned to idle and reported no valid
update. It did **not** create `/tmp/kisu/control_command_chk/` or copy anything
into `/aufs/kisu`; there was no candidate SWIP/SWUP to process.

This resolves the earlier scan-location debate for this build: the scan target
is the mounted USB mount (`/media/<volume-uuid>`), not only the internal
`/aufs/kisu` tree. Merely opening the Software Update screen is insufficient;
the **Update** action is the effective trigger.

## What this does and does not establish

Established:

- a clean FAT32 stick mounts and is indexed;
- live mount is read-write even though both config files say read-only;
- the Update action causes KISU to run its USB directory scan;
- with no SWIP/SWUP present, KISU finds zero SWE names and performs no
  extraction.

Not established:

- whether a real official SWIP is accepted and its exact filename/case rules;
- whether an unsigned or namespace-correct SWIP reaches the extraction path;
- whether the control-command branch runs before signature verification;
- whether the entry-name filter admits traversal, absolute-looking or symlink
  entries;
- any persistence or root-write primitive.

The official `UPD*.bin` sample packages are tar archives with uppercase
members, while the KISU binary contains lowercase filename regexes. The next
test must establish the exact expected USB layout using unmodified official
data before any hand-built manifest is tried.

**Follow-up (2027-01-01):** Offline inspection of official UPD packages and
the KISU filename-matching code is recorded in
[official-upd-layout-2027-01-01.md](official-upd-layout-2027-01-01.md). That
work indicates the uppercase/lowercase difference is handled by
case-insensitive matching in KISU; the live unmodified-package test is still
pending.
