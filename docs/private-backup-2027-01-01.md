# Private system backup — 2027-01-01

Once root access was available, the project began a read-only backup of the
head unit's firmware and system storage before continuing with USB or other
high-risk experiments. The raw images are **not** in this repository.

## Why take a raw backup now?

- A logical copy of the root filesystem is useful for software analysis but
  does not preserve the UBI/NAND and ext4 layout needed to study recovery.
- The live debug state gives access to MTD and eMMC devices that were not
  readable before the EVFS route worked.
- Future USB/KISU tests may change `/var` state, KISU staging or the debug
  switch. A pre-experiment baseline of those partitions and of the current
  stock firmware is valuable for comparing later changes.

## Capture method

The private backup directory is
`entrynav-private/dumps-20270101/`, with resumable capture scripts, complete
markers and a manifest.

- NAND partitions are read with `nanddump`.
  - `.clean` captures use `--omitoob --bb=padbad`: data only, with bad blocks
    padded.
  - For `mtd0`/`mtd1`, additional `.oob` captures contain OOB data only, not
    combined data+OOB streams.
  - OOB-only reads of the mounted `mtd2`/`mtd3` UBI partitions failed:
    `MEMREADOOB64` returned `EINVAL` and `MEMREADOOB` returned `EFAULT`.
    Their data-only captures are valid for extracting the UBI content but are
    not equivalent to a raw-NAND clone with OOB/ECC metadata.
- eMMC partitions are read with `dd`.
- Smaller captures were gzip-compressed during transfer. The 2.9 GB loopback
  partition and the remaining firmware/system volumes were transferred raw
  because on-unit gzip was CPU-bound. Every retained file has a SHA-256 entry
  in `manifest.sha256` or `manifest-raw.sha256`, plus a size in the matching
  `sizes*.txt`.
- Incomplete transfers are not promoted to completed files. The earlier
  interrupted compressed p3 and p6 transfers failed integrity and were
  discarded before being recaptured.

No device was written to produce these dumps.

## Completed and verified

All 16 retained captures passed their gzip/tar or raw-size checks and SHA-256
verification:

```text
eMMC header (mmcblk0-head-4M.gz)
eMMC boot areas (mmcblk0boot0.gz, mmcblk0boot1.gz)
eMMC p1 /var (mmcblk0p1-var.gz)
eMMC p2 /home (mmcblk0p2-home.gz)
eMMC p3 /mnt/loopback (mmcblk0p3-loopback.raw)
eMMC p4 partition-table entry (mmcblk0p4.gz)
eMMC p5 KISU (mmcblk0p5-kisu.gz)
eMMC p6 OptMMC (mmcblk0p6-optmmc.raw)
NAND mtd0 env data + OOB
NAND mtd1 fact data + OOB
NAND mtd2 ev_fs data (mtd2-ev_fs.clean.raw)
NAND mtd3 app data (mtd3-app.clean.raw)
logical root filesystem (rootfs-live.tar, 81,822,208 bytes)
```

`mmcblk0p1-var` is the important writable state partition (debug switch,
service persistence and runtime data). The captured p5 partition supplies the
KISU filesystem. The p3/p6 raw images were checked for ext4 superblock magic;
the two raw mtd images start with UBI magic.

Total retained data is about 4.1 GB. The rootfs tar was also extracted into the
private analysis directory for offline inspection.

## Not captured

The `mmcblk0p7` navigation volume is approximately 26 GB and remains the only
unbacked system/NAND/eMMC storage. The 2 TB external drive has ample free
space, but at the measured transfer speed this is a multi-hour session and it
is not needed for the boot, update or security software. It would be required
only for a complete vehicle-data image including maps. A dedicated session
can capture it later.

## Limits

- These are **data snapshots**, not a tested or proven restore procedure.
- No restored image has been booted.
- The restore method must account for MTD/UBI geometry, NAND bad blocks, OOB
  and the eMMC boot areas.
- OOB/ECC for the two large NAND images was not captured; do not assume the
  data-only dumps can be written back as complete raw-NAND clones.
- The backup was taken during the debug state. The current EVFS is the stock
  image after the live run's automatic restore, while `/var` still contains
  the debug switch.
- The raw images contain vehicle-specific data and possibly credentials. They
  must remain private and must never be committed to this repository.

The capture scripts resume from verified files, rebuild manifests and do not
promote incomplete transfers. A future restore helper should not be published
until its target layout and write path have been validated on a spare unit.
