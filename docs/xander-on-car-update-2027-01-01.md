# XanderSDK33 update: on-car hybrid DLT, label matching and revised routes

**Reviewed:** 2027-01-01 (Europe/London)
**Scope:** the delta from XanderSDK33's `8aafe66` README, reviewed earlier in
[public-upstream-update-2026-12-30.md](public-upstream-update-2026-12-30.md),
to `a78037e` (2026-12-30). No vehicle test was performed for this review. We
did not receive the raw DLT capture, a SWIP file, or logs from the reported
flash attempt.

**Later resolution (2027-01-01):** a live clean-FAT32 test on the project car
showed KISU scanning the mounted USB path after the **Update** action was
selected. That resolves the scan-location disagreement in favour of the
extracted `kisuswagnt` behavior; Xander's negative may have been a different
menu state or file layout. See the
[live root audit](live-root-audit-2027-01-01.md) and the
[USB research repository](https://github.com/entrynav-dev/entrynav1-usb-research).
The rest of this document remains the assessment of Xander's README as written.

**Sources**

- [XanderSDK33's repository](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering),
  at `a78037e`; the preceding update was `8aafe66`.
- The repository's [README at the reviewed commit](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/blob/a78037e/README.md).
- This project's exact-binary analysis in
  [kisu-update-feasibility-2026-12-30.md](kisu-update-feasibility-2026-12-30.md)
  and its public-source review in
  [public-upstream-update-2026-12-30.md](public-upstream-update-2026-12-30.md).

## Bottom line

The new README is a substantial and useful update. Its strongest new claim is
a **live DLT read from Xander's F31 over the ENET/HSFZ path after enabling
CAFD TRACE**, including the concrete requirement for a local DHCP lease. It
also reports that the unit labelled "110" has the same
`debug_mode_manager-3.9.0` binary as the `130_026_001` target, and adds
on-car observations about the USB update path and F028.

It does **not** add a third successful SSH unit. Despite the heading "SSH path
verified, on-car hybrid read working", the README's own results table still
marks "SSH root shell on the HU" as **"Not yet done (flash pending)"**. What
is reported as verified is the local preparation: the stock SWFL hash, the
debug-manager hash and root-password match, and the presence of L3/L4 key
material. The existing two developer units in this repository remain the
evidence for a working SSH result.

The new USB-software-update observation **conflicts with part of our
exact-binary finding** and is not sufficient to close that track. F028 remains
closed as an offline owner route, and the physical/RCM route remains
unresolved. The downstream Android Auto and HUD goals are proposals, not
capabilities demonstrated on the unit.

## What is new

### 1. A live hybrid DLT read on the ENET path

The README reports the following sequence on Xander's own 2015 F31 330d:

1. Set CAFD `00000DED`, group `3004`, byte `0x30040B` (HUTR/TRACE) from `00`
   to `01` using E-Sys FDL with L3 access, then reboot.
2. Run a one-lease, MAC-whitelisted DHCP server on the laptop. The report says
   the HU will not acknowledge the link-local traffic until it receives a DHCP
   offer for its MAC. In this setup it received `169.254.99.50` and TCP 3490
   answered.
3. Read the DLT stream. The report gives 260 seconds and 22,919 packets, and
   an example Tracker component import of an NIE semantic-desktop URL.

This is a valuable confirmation of the static hybrid-profile analysis: TRACE
can expose a read path over the existing ENET connection, without a USB
Ethernet adapter. It is **not** a shell. The report says the access is
read-only, that no secrets were seen in the stream, and that it is
non-persistent after reverting the coding or flashing.

Limits:

- The observation is author-reported and has no linked raw capture or pcap in
  the repository. The packet count and sample line are summaries.
- Only TCP 3490 is described as observed. The report does not establish which
  of 3804, 3806 or 48925 were checked, bound or reachable.
- It does not test the supported ASIX or D-Link USB adapters. The separate
  physical-dongle test in
  [shell-access-assessment.md](shell-access-assessment.md) remains unexecuted.
- The `169.254.99.50` address is particular to that laptop's DHCP/server and
  network setup. It must not replace the documented `192.168.0.2/24` static
  layout for the direct `usbDLink0` probe. Do not bridge either diagnostic
  network to a normal LAN.

This is a public report of a live DLT stream after a TRACE-only change on this
unit family, and it is consistent with the existing static and earlier
live-coding evidence. It improves the value of the DLT reconnaissance path but
does not turn DLT into an exploit or an SSH route.

### 2. The "110" label and the `130_026_001` binary

Xander reports an offline hash comparison showing that the
`debug_mode_manager-3.9.0` binary from the unit displaying a "110" iDrive label
matches the `130_026_001` target. The reported stock SHA-256 is
`85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4`.
Our [PSdZData verification](psdzdata-verification-2026-12-30.md) independently
found that same stock manager hash for `130_026_001`.

This resolves a version-label ambiguity for that reported unit and supports
the use of `130_026_001` research against it. It does not prove that every
unit marketed or labelled "110" is binary-identical, nor does it widen the
validated flash profile. Flash profiles still require the exact BTLD, EVFS,
SWFL, hardware and per-car data to be checked. Our own owner unit was already
confirmed as `130.026.001` by a different read-only inventory path.

### 3. Offline prerequisites and the unexecuted flash

The new README lists the exact stock SWFL size and hash
(`30,223,722` bytes,
`6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7`),
matching our existing verification. It also says the public root password was
verified against the reported unit's shadow hash and that L3/L4 material can
be derived locally from PSdZData plus `resource.jar`.

None of this changes the on-car risk findings already recorded here. The raw
EVFS flash overwrites vehicle-specific `/coding` and the SVK record, can leave
residual diagnostic state that keeps the display dark, and still has no
bench-proven brick-recovery or F101 SVK-repair path in this project. Xander's
remaining sequence is explicitly `--self-test`, `--compat-report`, then
patch/flash with a stock-SWFL recovery path. It is preparation, not a reported
third flash.

### 4. USB SWIP: a new observation that conflicts with our static finding

The update describes two on-car DLT sessions in which a USB stick mounted
successfully, but a SWIP placed on its root was not consumed. Xander reports
that KISU's scan used the internal `/aufs/kisu/swip` path on `mmcblk0p5` and
did not map the USB mount into its own namespace. A hand-built SWIP was then
rejected in about 10 ms for an XML namespace mismatch. The reported required
namespace is `bmw.com/2008/spc.data.swip`, not the
`magnetimarelli.com/...` value used in the test. The report also says
`SIGNVERIFYOPTION=1` requires a valid SHA-256/RSA signature and that no
signing key is available.

That is useful concrete test input. However, it does **not** agree with our
exact-binary analysis. We extracted the matching `kisuswagnt` and followed
`ScanMntPointAndCtrlCmd`; the agent scans mounted USB storage for
`updNNNNN.bin`, `swup_<hash>_<version>.bin` and
`swip_<hash>_<version>.xml`, and reaches the libarchive extraction path
described in [kisu-update-feasibility-2026-12-30.md](kisu-update-feasibility-2026-12-30.md).
The public report provides no filtered DLT extract, trace of mount arguments,
SWIP sample or reproduction of the `print_partitions` observation that would
resolve that difference.

The two observations could both be true for different scan phases, paths,
events or filesystems. The "put a SWIP on the USB root and KISU reads it"
version is now challenged by an on-car negative, but the underlying USB scan
and control-command extraction code still exists and the trigger is still
unresolved. KISU remains an offline/bench research track, not a closed route
and not a demonstrated exploit. Do not send a modified update to a vehicle to
settle the question.

### 5. F028 reaches the hybrid state, not root

Xander reports that `31 01 F028 01` returned `7F 31 7E` in sessions `03`
(extended diagnostic) and `60` (debug), and that session `02` (programming)
was refused with `7F 10 22` because the available keys do not include SA L5.
The report says ISTA itself can trigger F028 inside a programming session and
that this opens 3490. It concludes that this reaches the same TRACE/hybrid DLT
state, not a separate shell.

This agrees with the route verdict already recorded here: the L5 gate is not
bypassed, and online ISTA activity is not an owner-controlled offline entry
route. A working ISTA session would be useful for a bench experiment, but it
does not provide root or remove the need for the EVFS work.

### 6. Other route verdicts

- **D-Bus:** Xander's static review reports that `kisu.conf` and
  `com.magnetimarelli.mount1.conf` have broad send permissions, but that the
  system bus uses only the Unix socket with UID-based authentication. This
  supports treating D-Bus as a local post-exploitation surface, not a remote
  entry route. We have not independently rechecked all 22 policy files here.
- **`ceconn` accessory fuzzing:** the report describes a root process with
  useful capabilities and an old, weakly protected binary, but stands down
  because a crash could damage the USB subsystem on a unit without an
  accessible recovery port. That is a sound risk decision, not technical proof
  that the parser is unreachable or unexploitable. This project already
  deprioritises the fuzzing track behind KISU and was never going to fuzz the
  daily car.
- **Fusée Gelée / RCM:** the new README removes this from its viable-route
  list and says CVE-2018-6242 does not apply to a Tegra 2/T20. It still calls
  the unit "most likely" T20 and unresolved until an RCM PID read. This
  repository therefore records the author's conclusion as provisional, not as
  a measured proof of the SoC or exploit applicability. Card-edge UART/RCM
  remains an invasive, unvalidated hardware lead; do not rely on a T30 or
  Fusée Gelée assumption.

## Post-SSH goals proposed by Xander

The update ends with three open goals for after a root shell exists. They are
useful direction for this project but are not entry routes or demonstrated
features:

1. **Android Auto over USB.** Reuse the iAP2 USB transport work, then add an
   AOAP/H2BT/H2 path if the `ceconn` configuration is writable. The reading is
   that `libAndroid_plugin.so` and the existing A4A mode are not a Google
   Android Auto stack, so coding alone is not enough. The public CarPlay/AA
   work reviewed in
   [entrynav1-project-review-2027-01-01.md](entrynav1-project-review-2027-01-01.md)
   supports the general direction but has not proved a real-car AA result.
2. **Turn-by-turn on the OEM HUD.** Treat MOST150 FBlock `0x82` as the drawing
   surface; the open EntryNav2 code documents primitives, but the EntryNav1
   writer and a navigation metadata source remain to be reversed and joined.
3. **Speed-camera warnings on the HUD.** A later userland idea built on the
   same MOST path, with an external alert database and the HU's GPS. No
   implementation or vehicle test exists.

Xander states that these are at "step 0 (get root)" and that post-SSH work is
coordinated separately upstream. We should keep this repository focused on
the entry, restore and evidence questions until that prerequisite is met on
our own bench.

## Effect on this repository

| Area | Change after this review |
|---|---|
| Modified-EVFS SSH route | **No change to priority.** Still the only route with reported successful SSH units and a public `130.026.001` implementation. Xander reports offline agreement but has not flashed its unit. |
| TRACE/hybrid DLT | **Strengthened as a read-only observation path.** One author-reported live ENET capture now exists; DHCP is a documented setup requirement. Still no shell, and the physical USB adapters are untested. |
| USB software update / KISU | **Resolved by later live work.** A 2027-01-01 project-car test reached the SWIP signature extraction with a crafted `UPDxxxxx.bin` and replaced an existing root-owned `/var/tmp` marker before the placeholder SWIPs failed XML/schema validation. See the [KISU root file-write report](https://github.com/entrynav-dev/entrynav1-usb-research/blob/main/docs/kisu-root-file-write-2027-01-01.md). |
| F028/L5 | **No new entry route.** The report reaches hybrid DLT through ISTA, not root, and confirms the offline L5 blocker. |
| Remote D-Bus | Not promoted. The reported Unix-only bus is a local post-exploitation surface. |
| `ceconn` fuzzing | Even less attractive on risk grounds; technical question remains open but lower priority. |
| Card-edge RCM | Still unproven. The author's T20/Fusée conclusion is provisional because the SoC is not confirmed and no RCM test was done. |
| Post-SSH features | Recorded as proposals and linked to the wider CarPlay/AA review; not added to the attack-route priorities. |

## What would resolve the remaining questions

1. Publish a sanitised, filtered DLT capture or trace showing the interface,
   DHCP exchange, destination port, TRACE value and listeners for the ENET
   session. Reproduce it on a second unit and compare the result with the
   existing direct-Ethernet runbook.
2. If the USB/KISU disagreement is pursued, capture the mount source and
   `print_partitions` evidence from both a USB-insert event and an update-menu
   trigger. Then exercise the exact scanner and extraction helper in an
   isolated rootfs/bench with the correct namespace and a harmless marker
   target. Do not start with a car.
3. Obtain the RCM PID on a spare module before assigning T20/T30 or judging
   CVE-2018-6242 applicability. Until then, leave the physical route as a
   fallback rather than removing it from the risk register.
4. Keep the EVFS bench-validation sequence as the primary work. A live
   diagnostic log or an ISTA-triggered F028 does not replace root or reduce
   the need for coding/SVK backups and a tested stock restore.
