# Live EVFS run on the project car — 2027-01-01

**Unit:** owner's 2015 BMW 318d, HU_ENTRYNAV, software `130.026.001`,
BTLD `00001ABA`, CAFD `00000DED`
**Result:** the EVFS flash, stock-SWFL restore, coding restore and complete
`/coding` restore completed on the project's own car. Root SSH was kept active
for follow-up research.

This is the first live run performed by this project on its own vehicle. The
two earlier successful reports were from developer units.

## Preparation

The run used the safety-guarded work on the `entrynav-dev/entrynav1` fork,
not the standalone `entrynav-ssh/` wrapper in this repository.

Before any write:

1. The F101 inventory and full NCD/CPS and six `/coding` files were backed up
   into the private `entrynav-private/backups/` area.
2. The complete backup was checked offline with the restore-kit checker; it
   passed.
3. The charger-voltage gate required at least 13.0 V on two readings.
4. The original debug-switch file was captured as a private snapshot.
5. The EVFS fast mode was used with automatic stock-EVFS and coding restore.

These artifacts contain VINs, vehicle coding, switch state and credentials and
are not published here.

## Sequence and reported results

The integrated unlock:

```text
patched EVFS flash → temporary SSH/debug state
→ automatic stock EVFS restore
→ vehicle coding restore
→ mode and SVK checks
```

then the complete coding helper restored and verified the vehicle-specific
files:

```text
RESTORE OK: CAFD, NCD/CPS and /coding verified; HMI active
```

Recorded success signals included:

```text
STOCK RESTORE OK
CODING RESTORE OK
FINAL MODE CHECK OK: normal
FINAL SVK CHECK OK: 24 entries identical to the initial snapshot
RESTORE OK: CAFD, NCD/CPS and /coding verified; HMI active
```

The full iDrive menu and HMI were present after the restore. No E-Sys or
SVKManager repair was required for this run.

## Live state after the run

Read-only root inspection confirmed:

- SSH on TCP 22 was still available and returned UID 0;
- `debug_mode_manager status` reported `debug`;
- `/var/opt/firewall/switch` contained `04 86` (mode `0644 root:root`);
- `/bin/debug_mode_manager-3.9.0` was the stock 29,052-byte binary with
  SHA-256 `85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4`;
- the restored `/coding` files were present and the HMI was running.

A separate read-only F101 query over the diagnostic link after the run
returned 24 SVK entries and a byte-identical response to the pre-flash
snapshot, including its single BTLD record. This independently confirms the
SVK state recorded by the run log.

The six live `/coding` files (`APIX_CID`, `Audio_System`, `ExBox`, `HMI`,
`System_Adjustment` and `Telefon_Telematik_Online`) likewise matched the
pre-flash backup by MD5.

The private original-switch snapshot from the first root window contains
`08 24` with mode `0600`. That is the value to restore for factory-like
behaviour on this car. The earlier generic reference to `02 1D` in the stock
restore note should not be used instead of the captured per-car value.

## What this settles

- The EVFS path is no longer only a developer report: it has been exercised
  end to end on this project's own `130.026.001` car.
- The integrated flow restored the stock EVFS and returned the mode fields to
  normal during the live run.
- Complete backup/coding restore produced an active HMI, valid CAFD/NCD/CPS
  and an unchanged 24-entry SVK on this car.
- E-Sys was not needed for the live unlock or coding/file restore.
- The debug switch, not the temporary EVFS patch, is what kept SSH available
  after the stock manager was restored.

## Still open

- **Factory/field switch restore:** optional step 6 has not been run. Debug SSH
  is deliberately still active. Restoring the original switch and confirming
  port 22 closes is the next clean-up test.
- **Full brick recovery:** no failed-flash recovery or full-device restore has
  been tested. A data snapshot is not the same as a proven recovery procedure.
- **Cold-power persistence:** long power-loss/Bus-Ruhe persistence of the
  debug-switch state has not been controlled-tested. The car was away from
  the laptop and its uptime reset before the next session, yet debug mode and
  root SSH returned with switch `04 86` and the stock manager still present.
  That establishes survival across a normal reboot, not a controlled long
  cold-power/battery-disconnect test.
- **Final CheckMemory after the complete sequence:** not recorded as a live
  success signal in this run; confirm separately.
- **Other firmware variants:** the online flow remains limited to
  `130.026.001`. The offline-built `010.006.019` and `130.016.001` images have
  not been flashed on this car.
- **Independent bench repeat:** this run is on the project car, not a second
  bench with a pre-proven restore.

## Security state

The 130.x root credential is public in XanderSDK33's issue thread. Debug mode
opens SSH and the debug firewall on the current Ethernet path, so this state
must only exist on a trusted, isolated link. Restore the original switch when
research access is no longer needed; do not make this a permanent consumer
configuration.

At the time of this note, the vehicle is in the deliberate debug state rather
than the original factory-like state.
