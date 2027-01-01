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
`entrynav-private/dumps-20270101/`, with a resumable `capture.sh` and
`README.txt`.

- NAND partitions are read with `nanddump`.
  - `.clean.gz` files use `--omitoob --bb=padbad`: data only, with bad blocks
    padded.
  - `.oob.gz` files are OOB-only captures, not combined data+OOB streams.
- eMMC partitions are read with `dd`.
- Output is gzip-compressed during transfer.
- Every retained file must pass `gzip -t`; compressed SHA-256 hashes are in
  `manifest.sha256`, with compressed/uncompressed sizes in `sizes.txt`.
- A transfer that fails integrity is removed/quarantined and captured again.
  The interrupted p3 transfer was discarded rather than treated as valid.

No device was written to produce these dumps.

## Verified complete at the interruption

The owner had to leave the car, so the transfer was stopped cleanly. Nine
artifacts had passed gzip and SHA-256 checks:

```text
mtd0-env.clean
mtd0-env.oob
mtd1-fact.clean
mtd1-fact.oob
mmcblk0-head-4M
mmcblk0boot0
mmcblk0boot1
mmcblk0p1-var
mmcblk0p2-home
```

`mmcblk0p1-var` is the important writable state partition (debug switch,
service persistence and runtime data). The two NAND configuration partitions
and the eMMC header/boot areas were also captured.

## Pending when the car is available

```text
mmcblk0p3-loopback
mmcblk0p4
mmcblk0p5-kisu
mmcblk0p6-optmmc
rootfs-live.tar
mtd2-ev_fs.clean
mtd2-ev_fs.oob
mtd3-app.clean
mtd3-app.oob
```

The root filesystem and AppFS NAND volumes are the most important pending
items. The logical `rootfs-live.tar` captures the root filesystem's top-level
directories for convenient analysis.

The `mmcblk0p7` navigation volume (about 25 GB) is deferred because the Mac
has limited free space. It is not required to understand the boot/update
software, but it is part of a complete vehicle-data image.

## Limits

- These are **data snapshots**, not a tested or proven restore procedure.
- No restored image has been booted.
- The restore method must account for MTD/UBI geometry, NAND bad blocks, OOB
  and the eMMC boot areas.
- The backup was taken during the debug state. The current EVFS is the stock
  image after the live run's automatic restore, while `/var` still contains
  the debug switch.
- The raw images contain vehicle-specific data and possibly credentials. They
  must remain private and must never be committed to this repository.

The `capture.sh` script resumes from verified files, rebuilds the manifest and
quarantines incomplete transfers. A future restore helper should not be
published until its target layout and write path have been validated on a
spare unit.
