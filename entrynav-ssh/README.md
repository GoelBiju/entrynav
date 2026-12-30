# EntryNav1 SSH unlock — consolidated `130.026.001` implementation

This directory contains the first consolidated implementation of the EntryNav1
EVFS/SSH workflow. It combines:

- the first developer's CLI, HSFZ/UDS transport, per-car flash flow and root
  window handling ([BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1),
  MIT);
- the second developer's per-car F15A, charger-voltage gate, post-flash
  cleanup, stock fallback, standalone finalize, and NCD/CPS plus `/coding`
  backup/restore;
- BimmerSLO v1.0.0's latest multi-version EVFS builder; and
- this project's restore-kit checker and integration tests.

The online unlock, finalize and coding workflow is deliberately a **first cut
for one target only**:

- BTLD `00001ABA`, software `130.026.001`;
- EVFS `SWFL_00002465_130_026_001`;
- `/bin/debug_mode_manager-3.9.0`, 29,052 bytes, stock SHA-256
  `85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4`.

The 130.026.001 image is BimmerSLO v1.0.0's bench-tested
`a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5`.
The builder also has offline profiles for `010_006_019` and `130_016_001`,
matching BimmerSLO's published images, but neither has been flashed on hardware
and this cut does not permit them through the online unlock/restore flow.

> **Bench-only warning.** The underlying manual flash/finalize work was reported
> successful on two 130.026.001 units. This consolidated wrapper has only been
> tested offline and has **not** been run end to end on a vehicle. It erases
> and rewrites boot-critical EVFS, overwrites vehicle-specific coding and leaves
> an F101 SVK placeholder in the known workflow. Do not use it on a daily car.
> Use a restorable spare unit with stable power and a reviewed recovery path.

The wider evidence, known limitations and restore order are kept in the
[research repository README](../README.md), especially the
[EVFS evidence assessment](../docs/evfs-evidence-assessment-2026-12-30.md),
[second-car handoff assessment](../docs/evfs-second-car-handoff-2026-12-30.md),
[stock-restore method](../docs/evfs-stock-restore-2026-12-30.md) and
[KISU/attack-vector record](../docs/attack-vectors.md). This directory is the
implementation; those documents remain the evidence and safety record.

## Requirements

- Python 3.9 or newer (tested locally with Python 3.9).
- [`python-lzo`](https://pypi.org/project/python-lzo/) for the EVFS builder.
  Install from [requirements.txt](requirements.txt).
- PuTTY `plink` and `pscp` in `PATH` or supplied with `--plink` / `--pscp`.
  Windows default install paths are searched.
- OpenSSH `ssh-keyscan` and `ssh-keygen` for automatic host-key lookup, or a
  previously observed `--hostkey SHA256:...` fingerprint.
- Your own exact stock EVFS file
  `swfl_00002465.bin.130_026_001` (SHA-256
  `6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7`).
- Your own BTLD `00001ABA` L3 key file for `--l3-key`. No key material is
  shipped. It is a Python-assignment file containing `L3_N`, `L3_D`, `L3_E`
  and `L3_MODLEN`, as supplied by the usual PSdZData key-extraction tooling.
- Your own stock `debug_mode_manager-3.9.0` extracted from the matching
  firmware, only for the standalone finalize tool.
- The `F31_CODING_KEYS` key file described below, only for the coding
  backup/restore tool.
- The EntryNav1 root login password at runtime. It is never embedded.

## Files

| File | Purpose |
|---|---|
| `entrynav1_ssh_unlock.py` | Main CLI: `preflight`, `unlock`, `root-window`, `restore`, `cleanup` and offline `build`. |
| `entrynav1_uds.py` | HSFZ/UDS transport, inventory/SVK parsing, L3 authentication, voltage read, F15A parsing, key self-test and cleanup. |
| `entrynav1_remote.py` | Shared PuTTY `plink`/`pscp` layer, external password lookup, scanned/pinned host key and SSH-window polling. |
| `entrynav1_evfs_patch.py` | BimmerSLO v1.0.0's latest EVFS builder for `010_006_019`, `130_016_001` and `130_026_001`; `130.026.001` produces the upstream `a44b39…` image. |
| `entrynav1_finalize_ssh.py` | Standalone read-only state check or finalization: debug switch + stock manager + optional reboot verification. |
| `entrynav1_coding.py` | Standard-library NCD/CPS verification and HUTR/coding transport, with external coding keys. |
| `entrynav1_coding_backup_restore.py` | Private pre-flash NCD/CPS/`/coding` backup and post-flash restore/verification. |
| `entrynav1_restore_kit.py` | Offline checker for the stock EVFS plus a private coding backup. |
| `tests/` | Offline tests. No vehicle contact. |
| `NOTICE.md` | Attribution and licence scope for the two developers' work. |

## Safety and order of operations

Do not swap the order casually. The raw EVFS flash is the destructive step.

1. **Back up the car's own coding before flashing.** The flash overwrites NCD,
   CPS and `/coding`. Keep the backup private and offline.
2. **Use a charger or bench supply.** `unlock` and `restore` read the DME
   voltage twice and refuse below 13.0 V by default. `--skip-voltage-check` is
   only for a controlled bench supply.
3. **Read this car's own F15A.** `--f15a auto` reads the 13-byte long
   fingerprint from that unit's F101. An explicit 13-byte value is required
   for the recovery bypass.
4. **Use BimmerSLO v1.0.0's image builder.** The image is generated from the
   exact stock SWFL. The wrapper refuses a 130.026.001 output that does not
   match the upstream `a44b39…` reference.
5. **Expect residual flash state.** After the flash reset the CLI attempts
   cleanup automatically before the root window. If the display stays dark or
   a run was interrupted, use the separate `cleanup` command.
6. **Finalize via the root window.** Write
   `/var/opt/firewall/switch = 04 86`, restore the original debug manager from
   the downloaded running file (verified by hashes), reboot and verify. The
   main `unlock` flow does this automatically; the standalone finalize tool is
   for an interrupted run or a state check.
7. **Restore the car's own coding.** The flash wipes it. Use the coding restore
   tool only after debug SSH is available. Its complete wrapper was not rerun
   end to end on a vehicle; it is based on the second car's manual operations.
8. **Do not call a stock-EVFS reflash a complete field-mode restore.** It does
   not clear the persistent `/var` debug switch, restore coding or repair the
   F101 `TYPE_46` SVK placeholder. Follow the
   [stock-restore method](../docs/evfs-stock-restore-2026-12-30.md).

## Quick start

Create the environment once:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

The root password is requested with hidden input when needed. For automation
set `ENTRYNAV_ROOT_PASSWORD` (or `ENTRYNAV1_SSH_PASSWORD`) or pass
`--password-file`; do not commit these values.

### 1. Offline build

```sh
python entrynav1_ssh_unlock.py build \
  /path/to/swfl_00002465.bin.130_026_001 \
  ./swfl_00002465_patched.bin
```

Expected:

```text
EVFS version 130_026_001 (debug_mode_manager-3.9.0)
sha256 a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5
```

BimmerSLO's builder also accepts the stock `010_006_019` and `130_016_001`
files and produces their published offline images. This cut's unlock/restore
commands still require `130_026_001` and will refuse another EVFS profile.

### 2. Read-only preflight

```sh
python entrynav1_ssh_unlock.py preflight --gateway 169.254.x.x
```

This reads the SVK inventory, confirms BTLD `00001ABA` and EVFS
`SWFL_00002465_130_026_001`, reads the HU IP and reports whether TCP 22 is
already open. Omit `--gateway` to auto-discover; pass the direct HU IP for a
direct link.

### 3. Back up vehicle coding

This is ENET/UDS only and does not need SSH:

```sh
export F31_CODING_KEYS=/secure/path/coding_keys.json
python entrynav1_coding_backup_restore.py backup \
  --gateway 169.254.x.x \
  --local-ip 169.254.y.y \
  --backup-dir backups
```

The tool refuses a backup if the existing NCD signature does not verify. The
resulting directory contains VIN-coded data and must stay private. Do not use
another car's coding on this car.

### 4. Full unlock

```sh
python entrynav1_ssh_unlock.py unlock \
  --gateway 169.254.x.x \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --l3-key /secure/path/l3_00001ABA.py \
  --work-dir work
```

The L3 key is checked against the captured-response signature before any
network write. `--f15a auto` is the default. The flow asks for the root
password and confirmation (`UNLOCK`); `--yes` skips only the confirmation, not
the password. The transfer takes about 21-26 minutes on the reported units;
keep power and ENET connected.

Expected final success includes `FINAL: SSH OK` and `POST-FLASH CLEANUP OK`.
Use `--preflight` on this command or, preferably, the separate `preflight`
subcommand first. Useful safety options:

- `--min-voltage 13.0` — charger voltage threshold.
- `--skip-voltage-check` — controlled bench supply only.
- `--no-post-cleanup` — only with explicit reason; a dark display can result.
- `--cleanup-wait 240` — seconds to wait for the unit to answer for cleanup.
- `--f15a 13-hex-bytes` — override the per-car fingerprint only when you know
  it is correct.

If the run is interrupted after the flash and an SSH window is still present:

```sh
python entrynav1_ssh_unlock.py root-window \
  --gateway 169.254.x.x \
  --ssh-ip 169.254.z.z
```

### 5. Clear residual modes

```sh
python entrynav1_ssh_unlock.py cleanup --gateway 169.254.x.x
```

The display can stay dark after a raw flash until residual
flash/CommunicationControl state is cleared. Use this before assuming the HMI
or image is wrong.

### 6. Restore vehicle coding

After unlock/finalize and with root SSH available:

```sh
python entrynav1_coding_backup_restore.py restore \
  --backup backups/<car>/entrynav_original_YYYYMMDD-HHMMSS.json \
  --gateway 169.254.x.x \
  --local-ip 169.254.y.y
```

The tool writes NCD/CPS, waits for the reset and SSH, uploads `/coding`, reboots
and verifies CAFD, NCD signature, `/coding` bytes and `HMI.service`. It asks
for the root password unless supplied. Coding keys are loaded from
`F31_CODING_KEYS` or `coding_keys.json` next to `entrynav1_coding.py`.

The coding key file is JSON containing `"l3"` and `"ncd"` entries with
`modulus_hex`, `private_exponent_hex` and `public_exponent`. Both are 1024-bit
RSA with public exponent 3 for this target. Do not commit the file.

### 7. Stock-EVFS reflash (recovery only)

```sh
python entrynav1_ssh_unlock.py restore \
  --gateway 169.254.x.x \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --l3-key /secure/path/l3_00001ABA.py
```

This is not a complete brick or field-mode restore. It needs a responsive UDS
path, defaults to the car's F101 fingerprint, cannot replace a dead BTLD, and
does not clear the `/var` switch or restore NCD/CPS, `/coding` or the F101 SVK.
The prepared `--assume-btld 00001ABA --f15a <13-byte-hex>` fallback skips the
F101 inventory check for a responsive unit whose F101 is unreliable, but it was
not executed end to end on the second car. The coding restore still has to run
after the stock EVFS flash.

### 8. Standalone finalize and state check

```sh
python entrynav1_finalize_ssh.py \
  --gateway 169.254.x.x \
  --stock-binary /path/to/root/extracted/bin/debug_mode_manager-3.9.0 \
  --check-only
```

For an actual finalize:

```sh
python entrynav1_finalize_ssh.py \
  --gateway 169.254.x.x \
  --stock-binary /path/to/root/extracted/bin/debug_mode_manager-3.9.0 \
  --yes-really-finalize --reboot
```

`--stock-binary` is required and must be the 29,052-byte stock 3.9.0 build
with SHA-256 `85d94a…`. The writer refuses to proceed without
`--yes-really-finalize`. This tool is for resuming an interrupted unlock or
checking the final state; the main unlock does the same work automatically.

### 9. Offline restore-kit check

```sh
python entrynav1_restore_kit.py \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --coding-backup backups/<car>
```

This verifies file integrity and recorded pre-flash conditions. It does not
verify the NCD signature cryptographically, flash, write coding or repair the
SVK.

## Tests

```sh
ENTRYNAV1_STOCK_SWFL=/path/to/swfl_00002465.bin.130_026_001 \
  python -m unittest discover -s tests -v
```

The suite is offline. With the stock image(s) and `python-lzo`, it rebuilds the
published BimmerSLO reference images and verifies the CLI build path. Set
`ENTRYNAV1_STOCK_SWFL_DIR` to a directory containing the three
`swfl_00002465.bin.*` files to exercise all profiles; a single
`ENTRYNAV1_STOCK_SWFL` checks whichever version that file is. It also tests F15A
parsing, external password handling, finalize classification and the
restore-kit checker. Without stock-image variables, the builder tests that need
firmware skip; synthetic tests still run.

The last local run was 20 tests passing in the private Python environment with
`python-lzo`. No test contacts a head unit.

## Scope limits

- The online unlock/restore/finalize/coding workflow is limited to BTLD
  `00001ABA` / EVFS `130.026.001`. The EVFS builder itself is BimmerSLO
  v1.0.0's latest multi-version builder, so it can also produce the two newer
  offline images; only `130_026_001` has a reported hardware boot.
- BimmerSLO v1.0.0's Tkinter GUI and PSdZData-driven SSH Exploiter are **not**
  part of this first cut. They were reviewed in the
  [public upstream update](../docs/public-upstream-update-2026-12-30.md) and
  remain a later implementation step.
- This implementation uses BimmerSLO's `a44b39…` 130.026.001 image, not the
  second developer's `2e575f98…` image. Both are documented in the research
  record; the UBIFS index/CRC tolerance difference between them is unresolved.
- No full E-Sys/SVK repair, brick recovery, blind BTLD recovery, SVK F101
  re-registration or multi-firmware generalisation is included.
- The consolidated wrapper's flash → finalize → coding restore → stock restore
  sequence has not been validated end to end on a vehicle.

## Credits and licence

See [NOTICE.md](NOTICE.md). The first developer's MIT licence is reproduced in
[LICENSE](LICENSE); the second developer's code is used with permission and its
contribution is credited separately. No firmware, private keys, root password,
VIN, coding backup or raw vehicle capture is included here.
