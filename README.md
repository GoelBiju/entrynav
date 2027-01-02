# EntryNav Research
 
Owner-authorised, evidence-led research into the first-generation BMW
`HU_ENTRYNAV` infotainment unit ("EntryNav1") in a 2015 BMW 318d. The work
began with a spare bench unit and has now exercised the EVFS route on the
owner's car. This repository is the evidence, hazard and recovery record.

> **Current status (2027-01-02):** the EVFS method has now been run on the
> project's own car. The safety-guarded BimmerSLO fork completed the flash,
> stock-EVFS restore, vehicle-coding restore and six-file `/coding` restore;
> CAFD/NCD/CPS verified, both mode fields returned to normal, and the final
> SVK matched the initial 24 entries. On 2027-01-02 the captured original
> `/var` switch `08 24` was restored; OBD SSH and DLT are closed, and the car
> was left in field mode. A KISU-installed USB udev runner was verified in
> that field state. The USB debug-restoration branch, a KISU debug-switch
> payload and a clean field-mode KISU installation of the udev hook were then
> verified; after each test the car was returned to field mode. The test hook
> was subsequently removed, the original 96 rule restored and the test files
> cleaned up. A controlled cold-power-loss test, final `CheckMemory` and
> failed-flash/brick recovery remain unverified. See the [live EVFS run](docs/live-evfs-run-2027-01-01.md)
> and the [research log](docs/research-log.md).
>
> Two earlier developer units and BimmerSLO's public v1.0.0 release remain the
> cross-check. The consolidated implementation in
> [entrynav-ssh/](entrynav-ssh/README.md) is still offline-tested only; the
> live run used the safety-fork pipeline. The flash's overwrite of `/coding`
> and SVK on developer units, and its dark-display risk, remain documented.
>
> USB-only delivery research is now included in this repository:
> [usb-research/](usb-research/README.md).
> On 2027-01-01 that track demonstrated a USB-delivered root-level overwrite:
> KISU extracted a crafted SWIP symlink/hardlink pair and replaced a root-owned
> `/var/tmp` marker. No update was installed. On 2027-01-02 a KISU-installed
> udev rule survived a reboot and ran a script from a USB stick as root. The
> runner was then verified with the car in field mode. The USB
> debug-restoration branch, a KISU payload that re-enters debug mode and a
> clean KISU installation of the hook from field mode were then tested; the
> abort-only test package needed two **Update** selections and a manual
> head-unit restart. The test hook was subsequently removed and the original
> 96 rule restored. It is a batch command channel, not an interactive PTY.
> See the
> [KISU root file-write report](usb-research/docs/kisu-root-file-write-2027-01-01.md).
> XanderSDK33's latest update reports a live TRACE/DLT read and a
> "110"-label/`130_026_001` binary match but no third SSH flash; its USB-SWIP
> observation conflicts with our KISU USB scan evidence. See the
> [on-car update review](docs/xander-on-car-update-2027-01-01.md).
>
> **CarPlay and Android Auto (2027-01-02):** CarPlay recorded a short live
> run with audio, volume, moving video and iDrive input together, but the
> helper code used for it is not published. Android Auto has no physical-car
> result yet; its real-phone pre-car capture in IDEmu produced H.264 Baseline
> Profile 3.1 (800×480, CAVLC, no 8×8/B frames), inside the measured T20
> decoder envelope. The primary route is the direct-wired `SirNumb` client.
> See the
> [CarPlay index](docs/carplay/README.md) and
> [Android Auto index](docs/android-auto/README.md).

## Implementation

The first consolidated implementation lives in
[entrynav-ssh/](entrynav-ssh/README.md). It combines the first developer's
CLI, UDS transport and root-window flow with the second developer's per-car
F15A, charger-voltage gate, post-flash cleanup, stock fallback, finalize and
coding backup/restore, plus BimmerSLO v1.0.0's latest multi-version EVFS
builder and this project's restore-kit checker. The 130.026.001 image is now
BimmerSLO's `a44b39…`; the builder can also produce the `010_006_019` and
`130_016_001` images offline. The online unlock/restore workflow remains
limited to BTLD `00001ABA` / EVFS `130.026.001` in this cut.

The consolidated wrapper has passed offline tests only and has not been run
end to end on a vehicle. The 2027-01-01 live run used the safety-guarded
`entrynav-dev/entrynav1` fork, not this standalone wrapper. BimmerSLO v1.0.0's
Tkinter GUI and PSdZData-driven SSH Exploiter are documented in the
[public upstream update](docs/public-upstream-update-2026-12-30.md) but are not
part of this first implementation cut. This repository remains the evidence,
hazard and recovery record for the code.

## Attack vectors at a glance

An "attack vector" here is simply a possible way in. These are research routes,
not ready-to-run exploits. The table is ordered by current priority.

| Route | Plain-English idea | Where it stands | Next step |
|---|---|---|---|
| **EVFS debug-manager patch** | Temporarily patch a small debug program in the early firmware filesystem so the unit starts SSH. Once root is available, write a two-byte `/var` switch, restore the stock program and reboot; debug mode then persists under stock code. | **Primary, exercised live on this project's car.** Reported on two earlier developer units and now run on 2027-01-01 with complete backup, coding restore, normal mode checks and an unchanged 24-entry SVK. Debug SSH and switch `04 86` survived a later reboot between sessions. On 2027-01-02 the captured original switch `08 24` was restored; OBD SSH and DLT closed, and the car was left in field mode. [BimmerSLO/entrynav1 v1.0.0](https://github.com/BimmerSLO/entrynav1/releases/tag/v1.0.0) packages the 130.026.001 path and has offline-built images for `010.006.019` and `130.016.001`; only 130.026.001 has boot evidence. The two developer images differ (`a44b39…` and `2e575f98…`); the implementation follows `a44b39…`. Controlled cold-power-loss, final `CheckMemory` and failed-flash/brick recovery remain untested. | Complete cold-power, final `CheckMemory` and failed-flash recovery tests. |
| **HFS+ USB image (CVE-2012-2319)** | Insert a crafted HFS+ filesystem that triggers an old Linux kernel memory bug. | **Strongest known-CVE lead; confirmed offline and parked.** The exact `hfsplus.ko` lacks the bounds checks and the kernel has no stack protector or KASLR. Stock `ceconn` auto-loads HFS+, but a live FAT32 witness mounted read-write despite `MOUNT_READONLY=YES`; HFS+ mount mode is now unverified and `hfsplus_rename_cat()` may be reachable. There is no exploit, and malformed testing needs a kernel trace that this unit cannot currently provide. | Use a UART-equipped spare bench or an emulated ARM32 test kernel; TRACE=1 and OBD diagnostics are not kernel-console substitutes. Never assume HFS+ is read-only, and do not test it on the car. |
| **KISU update/recovery** | Trick the update or recovery installer into copying or running an attacker-placed file as root. | **Root-level overwrite of an existing file and an all-USB root command runner proven; no installed update.** A crafted PAX tar reached the SWIP signature-extraction stage, and two SWIP entries replaced a pre-existing root-owned `/var/tmp` marker before XML/schema validation failed and KISU recorded `Aborting installation`. On 2027-01-02 a KISU-delivered udev rule survived a reboot and ran a harmless stick script as root. After the original `08 24` switch was restored, the installed hook was verified in field mode with OBD SSH/DLT closed. A USB marker branch and a KISU payload then restored debug mode from field mode. With the original 96 rule restored, KISU installed the hook again from field mode; after one manual restart it ran a stick script as root. The abort-only package required two **Update** selections. The test hook was subsequently removed and the original 96 rule restored. | Complete cold-power and failed-flash recovery tests and final `CheckMemory`; harden the batch runner. The built-in Wi-Fi AP remained invisible in a second explicit-AP-MAC test and is antenna-dependent. See the [USB delivery research](usb-research/README.md) and the [root file-write report](usb-research/docs/kisu-root-file-write-2027-01-01.md). |
| **DLT and other network services** | Set `TRACE=01` in the head-unit coding to enable diagnostic Ethernet, then inspect old logging and control services. | **Reconnaissance only; no pre-root path.** Xander reports a live DLT read over ENET after TRACE. Live root inspection on the project car confirms DLT `2.9.0` and shows debug mode opening SSH (22) and DLT (3490) on `eth0`; many other services bind on all interfaces but are dropped by the firewall. No remote exploit is proven. | Keep DLT for observation; audit the live firewall and service bindings before treating other ports as reachable. |
| **Debug-mode root services (NATP / WiCoME `scp`)** | While debug mode is active, connect to application services that the debug firewall exposes and look for a parsing or command bug. | **Post-debug research surface, not an entry bypass.** Root inspection and direct TCP-connect checks confirmed TCP 2021 (`scp`) and 2011/6010 (`natp`) are open in debug mode. Field and hybrid firewall files close them. Both binaries are old, stripped, NX-only without stack canaries or RELRO. No exploit is known and no protocol request was sent. | Static protocol review and isolated emulation; do not fuzz the car. |
| **Media and image parsing** | Malformed MP3, MP4 or cover art is parsed by old TagLib, GStreamer or image libraries. | **Unverified.** The public EntryNav2 cover-art result has not been shown to apply to EntryNav1. | Identify exact libraries, trigger paths and process privileges; fuzz only in a lab. |
| **Hardware UART / boot ROM / storage access** | Open the module and use debug pins, UART, boot-ROM features or NAND/eMMC access. | **Physical fallback.** Live boot on the owner's unit reports `tegraid=20.1.4.0.0`, machine `p852`, and the exact kernel selects `CONFIG_ARCH_TEGRA_2x_SOC=y`, confirming the Tegra 2/T20 family for this car. XanderSDK33's separate 110.x unit still lacks an RCM PID read; its baseboard has no async UART and RCM USB0 is on the hidden card-edge. No public card-edge pinout is known. | Work on a spare module; physical recovery remains unproven despite the SoC identification. |
| **F028 / L5 debug activation** | Use BMW's official debug-enable workflow. | **Closed for offline owner tools.** It needs online backend authority and an L5 key that is not in the available offline data. Xander's new report says online ISTA can trigger F028 inside a programming session and reach the hybrid/DLT state, but not a shell. | None unless genuine online access is available. |

**Operational warning:** the raw EVFS flash replaces the vehicle-specific
`/coding` files and resets the SVK. A backup of the exact car's NCD/CPS and
`/coding` must be taken before flashing and restored afterwards, or features
such as navigation and telephone disappear. The flash also leaves residual
diagnostic state that must be cleaned up or the display can stay dark. A
stock-EVFS restore method and offline kit checker are now documented, but the
stock reflash is not yet bench-validated and does not fully repair the SVK
entry; see the [EVFS stock-restore method](docs/evfs-stock-restore-2026-12-30.md).

**These are not entry routes by themselves:**

- The **root password** only helps after a shell or login prompt is reachable.
- **Apple authentication coding** (`HasAppleAuth` / `API_APPLE_AUTH_CHIP_ON_OFF`)
  is a variant and iAP2 question, not a root route or CarPlay projection. See
  the [Apple-auth findings](docs/apple-auth-variant-2026-12-30.md).
- **Coding a debug flag in CAFD** does not work; `TRACE=01` enables diagnostic
  mode, not SSH.
- **Re-signing a SWFL** (a modified firmware container) remains an unverified
  claim. No EntryNav1 method is known; the EVFS result works by preserving the
  stock SWE descriptor instead.
- **EntryNav2 or EntryEvo** tools and exploits do not automatically apply to
  this older EntryNav1 unit.

## Research developments

| Date | Development | Why it matters |
|---|---|---|
| 2026-12-29 | **Owner unit baseline recorded.** Read-only ENET identified the head unit and its `130.026.001` software. Eighteen SWFL versions match the developer's unit; one navigation metadata version differs. | We know which exact firmware and hashes to study. See the [owner baseline](docs/owner-unit-baseline.md). |
| 2026-12-29 | **Public leads sorted.** F028 requires online authority; `TRACE=01` only selects hybrid/DLT mode; there is no CAFD debug switch. | Rules out dead ends and avoids repeating already-answered questions. |
| 2026-12-29 | **First EVFS report received.** Screenshots described a modified EVFS producing root SSH. | First concrete EntryNav1 shell claim, but unverified at that point. |
| 2026-12-30 | **Developer evidence checked.** Report, flash/live logs and scripts arrived; all 12 manifest hashes matched. E-Sys was not a prerequisite. The image was written with raw UDS, and SSH survived after the stock manager was restored. | Establishes the leading method on one developer bench unit. |
| 2026-12-30 | **PSdZData and stock-binaries verified.** The exact stock EVFS and debug-manager hashes matched, and the reported patch produced the expected patched manager. | The software inputs are confirmed. Our earlier offline rebuild was later found incomplete and was superseded. |
| 2026-12-30 | **Second-car handoff received.** A second developer reports a successful EVFS flash, finalize and coding restore on an F31 316d. The dark display was residual flash/CommunicationControl state, cleared by cleanup. The flash overwrote `/coding` and the SVK record; NCD/CPS and `/coding` were restored from the car's own backup, leaving the `TYPE_46` F101 entry open. | Raises the evidence to two developer units and makes vehicle-specific coding backup/restore mandatory. See the [second-car assessment](docs/evfs-second-car-handoff-2026-12-30.md). |
| 2026-12-30 | **Second-car EVFS builder reproduced.** The second developer's corrected builder reproduces the second-car hardware-tested SWFL (`2e575f98…`), including the UBIFS index-branch update and no-end-marker LZMA1 stream. | Our earlier `7cb624db…` candidate is superseded and must not be used. Our own car and brick recovery are still untested. |
| 2026-12-30 | **Public first-developer code reviewed.** [BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) now publishes an MIT CLI (initial release `70788f5`) with build, preflight, unlock, root-window and stock-restore commands. Its builder reproduces the bench-tested `a44b39…` image; the second developer's builder produces the different `2e575f98…` image. The public CLI's complete flow has not been rerun end to end, and the second developer's EVFS tooling repository is private. | There are two hardware-tested 130.026.001 tool/image variants; use each tool with its matching image. See the [EVFS evidence assessment](docs/evfs-evidence-assessment-2026-12-30.md). |
| 2026-12-30 | **L3 programming key validated.** The owner supplied it privately; it passed the developer client's captured-response self-test and an independent calculation. | Removes the cryptographic blocker. The key is not published, and this is not the L5 debug key. |
| 2026-12-30 | **Public upstream update reviewed.** BimmerSLO published v1.0.0 with the 130.026.001 method, offline patches for two further EVFS versions, a GUI and a PSdZData-driven SSH Exploiter. We rebuilt all three published image hashes locally; only 130.026.001 has been booted. Xander's issue #1 now links the working public SSH method, and the 130.x root credential was posted there. A community ESP32 test of the supported USB-Ethernet adapters was negative in field and hybrid mode. | The EVFS route is now public, but the two new images are untested and the USB-Ethernet fallback has one negative emulation result. Per-car F15A, voltage gating and cleanup still come from the second developer's handoff. See the [upstream update](docs/public-upstream-update-2026-12-30.md). |
| 2026-12-30 | **Apple-authentication variant findings.** Issue #2 reports `HasAppleAuth` as an AFS variant property and `API_APPLE_AUTH_CHIP_ON_OFF` as a readable/codable telematics item; a live 130.008 read shows it active. Physical chip population remains unmeasured. | A useful read-only CarPlay/iAP2 question, but not a shell, code-execution or projection result. See the [Apple-auth findings](docs/apple-auth-variant-2026-12-30.md). |
| 2026-12-30 | **Consolidated 130.026.001 implementation added.** The first cut is in [entrynav-ssh/](entrynav-ssh/README.md): the first developer's CLI/UDS/root-window flow plus the second developer's per-car F15A, voltage gate, cleanup, finalize, stock fallback and coding backup/restore. The image builder was then switched to BimmerSLO v1.0.0's latest multi-version builder, making `a44b39…` the 130.026.001 image and adding offline `010_006_019`/`130_016_001` builds. | Code and offline tests are in the research repository: 20 offline tests pass, but the consolidated wrapper has not been bench-tested end to end. The online flow remains 130.026.001-only; BimmerSLO's GUI/SSH Exploiter remain a later cut. |
| 2026-12-30 | **HFS+ path assessed and parked.** The exact kernel and `hfsplus.ko` confirm CVE-2012-2319 with no stack protector or KASLR, but the read-only mount limits the reachable copy and no kernel console or persistent crash trace is available. | Static analysis is complete, but an exploit or harmless trigger cannot be validated on this unit. See the [HFS+ feasibility assessment](docs/hfsplus-usb-feasibility-2026-12-30.md). |
| 2026-12-30 | **KISU extraction path identified.** The exact root-owned agent extracts SWPC entries into `/tmp/kisu/control_command_chk/` using libarchive 2.8.4 with unsafe path and symlink handling. Signature verification sits outside that scan chain, but the entry filter, ordering and trigger are unproven. | A credible userspace root-write candidate that needs no kernel exploit or UART. See the [KISU feasibility assessment](docs/kisu-update-feasibility-2026-12-30.md). |
| 2026-12-30 | **EVFS stock-restore method and checker added.** The stock image, NCD/CPS, six `/coding` files and F15A can be preserved and checked offline. Returning to field mode also requires restoring the original `/var` switch after coding repair. The stock reflash is unexecuted and the F101 SVK entry remains open. | Separates restorable coding from the unresolved SVK record and records the restore order for a bench test. See the [EVFS stock-restore method](docs/evfs-stock-restore-2026-12-30.md). |
| 2026-12-30 | **Carlink/CCPA build decision recorded.** The Android Carlink app and the Fedora `carlink_linux` binary cannot run on the 130.026.001 runtime. The realistic wired path is either the retained direct-wired CarPlay payload (no dongle) or a small headless receiver for a CPC200-CCPA adapter, whose wired phone port covers both CarPlay and Android Auto. | No receiver has been built or tested. The untested display pipeline is the first gate for both routes; the dongle route then needs PC-side wired validation before a port. See the [Carlink build plan](docs/carlink-entrynav1-build-plan-2026-12-30.md). |
| 2026-12-30 | **Open-source CarPlay foundation verified locally.** The GPL-3 EntryNav2 `entry-carplay` core links against a 40-function mock EntryNav1 HAL from `SimonRenggli1/entrynav1-carplay`. We reproduced the host NCM, panel and mock tests and built a 32-bit ARM hard-float mock binary with glibc 2.7 symbols and no extra runtime libraries. | The remaining direct-wired CarPlay work is the real EntryNav1 display/audio/input HAL, not the phone protocol. This is a build proof, not a hardware test; CCPA remains the permissive route for Android Auto/both via its Unlicense protocol. See the [open-source basis](docs/carlink-entrynav1-build-plan-2026-12-30.md#open-source-basis-what-to-fork-and-what-to-write). |
| 2027-01-01 | **Primary EntryNav1 projects reviewed.** `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` reports wired-CarPlay video on one F31 with its older software decoder (no audio, artifacts, unstable sessions); the newer decoder is offline-only. Its public `carplay-en1` HAL for the GPL core exists but has not run end-to-end. `SirNumb/entrynav1-android-auto` is a new Unlicense AA client with QEMU/IDEmu work but no real-car/phone result; its open PR says the current tree has NEON and USB defects. The offline field also gained a first-hand report of original HmiMain3D in a separate 130.016.001 QEMU setup. | Only the CarPlay video report is a physical-car result, and it is partial. CarPlay video, no audio, and unvalidated Android Auto remain distinct evidence levels. See the [project review](docs/entrynav1-project-review-2027-01-01.md). |
| 2027-01-01 | **XanderSDK33's on-car update reviewed.** The new README reports a live DLT capture over ENET after a TRACE coding change, with a local DHCP lease required, and matches the "110" unit's debug manager to the `130_026_001` hash. It adds a negative USB-root SWIP observation that conflicts with our extracted KISU scan path, keeps F028 as a hybrid/DLT path rather than root, and records open post-SSH AA/HUD goals. Its own results table still marks SSH as pending. | This strengthens the read-only TRACE/DLT path and the label-to-binary match without adding a third SSH unit. KISU remains open and the physical dongle/RCM paths remain unmeasured. See the [on-car update review](docs/xander-on-car-update-2027-01-01.md). |
| 2027-01-01 | **EVFS live run completed on the project car.** Using the safety-guarded BimmerSLO fork, the full backup/unlock/stock-restore/coding-restore sequence completed; the final mode audit was normal, the SVK matched all 24 initial entries, CAFD/NCD/CPS and `/coding` verified, and the HMI returned. A later reboot restored root SSH and debug mode with switch `04 86` still set. | Moves EVFS from developer-only evidence to a live-tested route on this car. Original switch restore, controlled cold-power-loss testing, final CheckMemory and brick recovery are still open. See the [live run record](docs/live-evfs-run-2027-01-01.md). |
| 2027-01-01 | **Public USB-only research opened.** The KISU/USB work now has a dedicated research record with the live binary hashes, menu-gated scan evidence, safety gates and test plan. | Keeps the unproven USB delivery chain separate from the working ENET/EVFS path. See [usb-research](usb-research/README.md). |
| 2027-01-01 | **Root-level system map and attack-surface audit.** The debug root shell confirmed the software layout, DLT 2.9.0, the T20 platform, root service ownership and firewall handling. In debug mode TCP 22, 3490, 2021, 2011 and 6010 are reachable on ENET; the latter three are root-owned NATP and WiCoME services and are closed by field/hybrid rules. Ports 3804/3806 and 48925 had no live listener. | Replaces pre-root guesses with live socket/firewall evidence and identifies new post-debug audit targets. See the [system architecture](docs/system-architecture.md) and [live root audit](docs/live-root-audit-2027-01-01.md). |
| 2027-01-01 | **Clean USB stick and KISU trigger measured.** A fresh FAT32 stick mounted from `/dev/sda1` and was indexed. Insertion and opening the Software Update screen alone did not scan; selecting **Update** made KISU scan the mounted USB path, find zero SWE names and report no valid update. CEConn mounted it read-write via its `coding_ro:false` path, despite `MOUNT_READONLY=YES`; the HFS+ read-only assumption is therefore unsafe. | Confirms the Update action and USB mount as the trigger target but does not yet exercise SWIP extraction. The HFS+ track must re-check mount flags before any hardware test. See the [USB trigger record](usb-research/docs/clean-usb-trigger-test-2027-01-01.md). |
| 2027-01-01 | **KISU USB root file-write exploit demonstrated.** A specially shaped PAX `UPDxxxxx.bin` reached KISU's SWIP signature-extraction stage. Two distinct SWIP IDs selected both a symlink and a hardlink-with-data entry; libarchive 2.8.4 options `0xE7` followed the symlink and replaced an existing root-owned `/var/tmp` marker. KISU then aborted due to the invalid SWIP manifests. No update or SWUP was installed. | First live USB-only root write on the car, performed while it was deliberately in debug mode for observation. Remaining gates: final `/var/opt/firewall/switch` write and reboot, stock/field-mode operation, and a USB-only or built-in-WiFi interactive shell. See the [public exploit report](usb-research/docs/kisu-root-file-write-2027-01-01.md). |
| 2027-01-01 | **Private system backup completed (critical set).** Sixteen verified captures cover the eMMC header/boot areas, p1-p6 excluding navigation data, both NAND firmware volumes and a logical rootfs. NAND OOB for mtd2/mtd3 was unavailable; the 26 GB navigation partition remains deferred. | Preserves the stock firmware, writable/debug state and KISU/AppFS content before further tests. This is backup evidence, not a tested restore. See the [backup record](docs/private-backup-2027-01-01.md). |
| 2027-01-02 | **USB recovery, KISU switch write and clean field-mode install verified.** Starting from field mode, inserting the stick with a `restore-debug` marker made the installed udev hook write `04 86` and reboot into debug mode. A KISU payload also wrote the switch from field mode. After the original 96 udev rule was restored, KISU installed the hook from field mode; after one manual restart it ran a stick script as root. No update was installed. The test hook was subsequently removed and the original 96 rule restored. | Confirms a USB-only root command channel, its recovery branch and installation from field mode. The abort-only package required two **Update** selections and a manual head-unit restart. Cold-power persistence, final CheckMemory and failed-flash recovery remain open. See the [research log](docs/research-log.md). |
| 2027-01-02 | **CarPlay live run: audio, volume, video and input together.** The F31 run used 15 fps/two threads, ALSA/JACK, the AuxIn 24.0C replacement/F4/CM chain and the RHMI proxy plus big-endian E5 bridge. | Short (~4 minute) run; not completely fluid; helper source unpublished and chain non-persistent. The public GPL HAL is a separate, not-end-to-end-tested route. See the [CarPlay index](docs/carplay/README.md) and [next actions](docs/carplay/entrynav1-carplay-next-actions-2027-01-02.md). |
| 2027-01-02 | **Android Auto: no-new-hardware route and public IDEmu environment.** Direct wired AA via `SirNumb` is the primary route; Tsherkin is the offline test/pixel reference. The public IDEmu EntryNav1 fork runs the stock HMI and the author reports a real Samsung phone session there. CCPA/Carlink is reference-only because it requires a dongle. | No physical Android Auto result. Real USB AOA, NVOMX, ALSA, display timing and camera remain unverified. See the [Android Auto index](docs/android-auto/README.md). |
| 2027-01-02 | **Android Auto car test prepared, not run.** H.264 dump analysis, decoder test procedure and wider car-validation matrix were added. | The next car session tests USB/decoder baseline; the plan explicitly avoids conflating a decoded-frame log with correct pixels, visible display, audio or safety. See the [hardware test plan](docs/android-auto/entrynav1-android-auto-hardware-test-plan-2027-01-02.md). |
| 2027-01-02 | **Real Android Auto phone captured in IDEmu.** The current `en1_aa` client with a Samsung SM-S928B (Android 17, AA 18.2.664664-release) received Baseline Profile 3.1, 800×480, CAVLC, no 8×8, no B frames. The dump has 1,476 picture starts (1 IDR, 1,475 P); ffprobe agrees. Android Auto's map/music UI was visible on the emulated HMI and the stock menu returned on stop. | Real-phone/emulated-HMI evidence only; physical USB AOA, NVOMX, pixels and car display remain untested. The profile result means the car hardware-decode test is now a validation, not a profile search. See the [Android Auto index](docs/android-auto/README.md). |
| 2027-01-02 | **App packaging and USB delivery boundaries planned.** The host GUI, app catalog and USB preparation stay host-side; `entrynav-appmgr` remains the car-side installer and package-format owner in `entrynav-tools`; app runtimes remain in their own repositories. KISU remains bootstrap/recovery, with a staged Android Auto prototype before appmgr service bundles. | Planning only: no app catalog UI, signed package, service-bundle installer, restricted USB trigger or car-side Apps page exists yet. See [apps/README.md](apps/README.md). |
| 2027-01-02 | **Connectivity and Bluetooth access assessed offline.** The TCB is a real BMW-service cellular path but was inactive and is not a general internet APN; the SD8688 Wi-Fi radio is present but its RF/antenna path is the likely blocker; and a KISU helper could serve SSH over Bluetooth PAN only after the proprietary stack creates a PAN interface. Bluetooth is not the CarPlay/Android Auto session transport. | Prevents treating root, generic Bluetooth or the telematics SIM as a WAN or projection fix. Next checks are TCB public egress, physical Wi-Fi RF inspection and PAN availability. See the [connectivity assessment](docs/connectivity-and-bluetooth-access-2027-01-02.md). |
| 2027-01-02 | **Android Auto upstream refresh before the car test.** The primary AA client/release, IDEmu main, CarPlay main and Tsherkin are unchanged. New AA issue #4 concerns a different non-nav `130.008` SWFL set; CarPlay issues #6/#7 add a tester offer and a stock USB-media observation. BimmerSLO v1.7.8 adds EVFS/SSH logging on top of recent safety fixes, while its white-screen/flash issue remains open; the `entrynav-tools` app manager is experimental and unsigned. | No change to P1: use the same `v0.1.1-alpha` binaries and kit, restore debug root separately and do not add a flash or HMI-plugin install to the AA session. See the [upstream refresh](docs/android-auto/entrynav1-android-auto-upstream-refresh-2027-01-02.md). |

**Bottom line:** the EVFS route is now live-tested on the project car as well
as reported by two earlier developer units. The run restored stock EVFS,
vehicle coding and all six `/coding` files, returned the mode fields to normal
and matched the initial 24-entry SVK. On 2027-01-02 the captured original
switch `08 24` was restored through the debug root shell; OBD SSH and DLT
closed, and the car was left in field mode. The KISU-installed USB runner was
verified in that state. The USB debug-restoration branch, KISU debug-switch
payload and a clean field-mode KISU installation of the hook were then
verified; the car was returned to field mode after the final test. The next
controls are a controlled cold-power-loss test, final `CheckMemory` and a
tested failed-flash recovery path; these remain open. The test hook was
subsequently removed, the original 96 rule restored and the test files
cleaned up.
The repository's standalone [entrynav-ssh/](entrynav-ssh/README.md) wrapper
remains offline-tested only; the live run used the safety-guarded fork.
USB-only delivery is the next research track, recorded in [usb-research/](usb-research/README.md).

## Key terms

| Term | Plain-English meaning |
|---|---|
| **EntryNav1 / EN1** | First-generation BMW `HU_ENTRYNAV` head unit. |
| **Root shell / SSH** | A full administrative command prompt; SSH is the remote login service used to reach it over a network. |
| **EVFS** | An early filesystem partition on the unit that contains boot-time firmware and the debug manager. |
| **SWFL / SWE** | BMW's firmware container format and its signed metadata/descriptor. |
| **HSFZ / UDS** | Diagnostic protocol used over Ethernet to read or flash control units. |
| **L3 key** | Private programming-authentication key used to enter the flashing session. It is not the L5 debug key. |
| **F15A** | A 13-byte, per-car programming fingerprint. Read it from that car's F101; do not reuse another unit's value. |
| **F028 / L5** | BMW's official debug activation path and the higher-level key needed for it. |
| **CheckMemory** | A flash-time consistency check. The mismatched result did not stop the tested units booting; the value after the later coding restore was not recorded. |
| **CAFD** | BMW coding data. Values here control vehicle/head-unit features. |
| **NCD / CPS** | Vehicle-specific coding data and its signed container. Back these up before flashing; generic factory coding is not a substitute. |
| **SVK** | The software/hardware inventory list. The raw EVFS flash resets it; one SWFL entry can remain as a `TYPE_46` placeholder after coding restore. |
| **TRACE=01** | A CAFD value that enables diagnostic/logging mode. It does not enable SSH. |
| **KISU** | BMW's software update and recovery framework. |
| **DLT** | A diagnostic logging protocol and daemon. |
| **Bench unit / restore path** | A spare unit plus a proven way to return it to stock if a flash fails. |

## Start here: reading path

### Understand the target

- [Identifying your unit](docs/identifying-your-unit.md) — read the installed
  HWEL, BTLD, CAFD and SWFL inventory with a read-only ENET connection, and
  understand which tools are optional.
- [Attack-vector assessment](docs/attack-vectors.md) — the full reasoning,
  evidence and open questions behind the table above.
- [Owner unit baseline](docs/owner-unit-baseline.md) — the confirmed inventory
  for our car and what the `130.026.001` branch means.
- [Magneti Marelli software architecture](docs/system-architecture.md) — the
  live-root map of storage, systemd/PSM, HMI, navigation, speech,
  connectivity, MOST middleware, update and security boundaries.

### The active EVFS route

- [Live EVFS run on the project car](docs/live-evfs-run-2027-01-01.md) — the
  2027-01-01 execution, verified restore results, current debug state and the
  checks still outstanding.
- [EVFS exploit-chain overview](docs/evfs-exploit-chain.md) — a six-stage
  visual and plain-language explanation of the temporary patch and the lasting
  `/var` switch.
- [Second-car handoff assessment](docs/evfs-second-car-handoff-2026-12-30.md)
  — the new successful car report, coding backup/restore, display cleanup and
  corrected image builder.
- [EVFS debug-patch report assessment](docs/evfs-debug-patch-assessment.md) —
  the original modified-EVFS direct-flash claim, with its evidence gaps and
  safety prerequisites.
- [Developer evidence assessment](docs/evfs-evidence-assessment-2026-12-30.md)
  — what the original report, logs and scripts confirmed and what remained
  uncertain at that stage.
- [PSdZData verification and offline rebuild](docs/psdzdata-verification-2026-12-30.md)
  — the stock EVFS/manager hashes, second-car rebuild verification, L3-key validation and
  remaining bench requirements.
- [EVFS reproduction information request](docs/evfs-reproduction-information-request.md)
  — the retained original checklist, now mostly answered. Remaining questions
  concern our own car, brick recovery and the F101 placeholder.

### Other routes, plans and records

- [USB-only delivery research](usb-research/README.md)
  — the live KISU/USB baseline, menu-gated scan evidence, safety gates, test
  plan and scripts.
- [App packaging and USB delivery plan](apps/README.md) — host versus car-side
  ownership, the package/catalog model, the staged Android Auto prototype and
  the later service-bundle and car-side Apps-page work.
- [First developer's public EntryNav1 repository](https://github.com/BimmerSLO/entrynav1)
  — MIT-licensed v1.0.0 builder, UDS client, GUI, SSH Exploiter and end-to-end
  CLI, including a stock restore command. Its latest EVFS builder is the one
  used by the implementation.
- [XanderSDK33's public hardware teardown](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering)
  — baseboard, UART and RCM investigation of the separate 110.x unit. The
  second developer's repository is a fork of it. The second car's private EVFS
  tooling is compared through the supplied handoff package.
- [XanderSDK33's on-car update](docs/xander-on-car-update-2027-01-01.md) —
  the reported live ENET/DLT read, the "110"/`130_026_001` binary match, the
  conflicting USB-SWIP observation and the revised route verdicts.
- [EVFS stock-restore method](docs/evfs-stock-restore-2026-12-30.md) — the
  stock image, coding/NCD/CPS restore order, `/var` switch cleanup and the
  unresolved F101 SVK entry.
- [KISU feasibility assessment](docs/kisu-update-feasibility-2026-12-30.md) —
  exact-binary extraction findings, signature-ordering questions and the
  isolated tests needed before any package work.
- [KISU bench test plan](docs/kisu-bench-test-plan-2026-12-30.md) — the staged
  static, container and spare-unit tests, existing package baselines and stop
  conditions.
- [HFS+ USB feasibility assessment](docs/hfsplus-usb-feasibility-2026-12-30.md)
  — the exact kernel and module findings, why read-only mounting limits the
  path and why the track is parked.
- [Shell-access assessment](docs/shell-access-assessment.md) — evidence table,
  route scorecard, DLT caveat and the direct-interface test runbook.
- [Connectivity and Bluetooth access assessment](docs/connectivity-and-bluetooth-access-2027-01-02.md)
  — TCB internet limits, the Wi-Fi RF-path finding and the Bluetooth PAN-to-SSH
  feasibility gate.
- [Live root audit, 2027-01-01](docs/live-root-audit-2027-01-01.md) —
  privileged service owners, sockets, firewall reachability, SUID inventory and
  newly visible root-service candidates.
- [Private system backup, 2027-01-01](docs/private-backup-2027-01-01.md) —
  what was dumped after root access, integrity checks, partial status and the
  still-pending firmware/navigation volumes.
- [Experiment register](docs/experiment-register.md) — itemized tests, evidence
  grades, success signals and stop conditions.
- [MINI-EntryNav1-CarPlay assessment](docs/external-carplay-lab-assessment.md)
  — what the public CarPlay lab did and did not demonstrate.
- [CarPlay research index](docs/carplay/README.md) — the latest live result,
  unpublished helper dependencies and prioritized next actions.
- [Android Auto research index](docs/android-auto/README.md) — current direct
  AA route, IDEmu evidence, upstream decision and test documents.
- [Carlink/CCPA build plan](docs/carlink-entrynav1-build-plan-2026-12-30.md)
  — why neither Carlink application binary is a drop-in, the direct-wired
  CarPlay alternative, and the gated design for a headless CCPA receiver.
- [EntryNav1 CarPlay/Android Auto project review](docs/entrynav1-project-review-2027-01-01.md)
  — what the current public wired-CarPlay, Android Auto and offline HMI
  projects have and have not demonstrated on hardware.
- [130.026.001 artifact request](docs/artifact-request-130.026.001.md) —
  historical request, largely fulfilled by the verified local PSdZData set.
- [Research log](docs/research-log.md) — dated work record and open questions.

## Repository layout

```text
entrynav-ssh/             # consolidated 130.026.001 implementation and its tests
apps/                     # app packaging, catalog and USB delivery planning
docs/
  identifying-your-unit.md
  owner-unit-baseline.md
  shell-access-assessment.md
  attack-vectors.md
  experiment-register.md
  evfs-debug-patch-assessment.md
  evfs-evidence-assessment-2026-12-30.md
  evfs-second-car-handoff-2026-12-30.md
  evfs-exploit-chain.md       # plus .png and .svg artwork
  evfs-reproduction-information-request.md
  evfs-stock-restore-2026-12-30.md
  psdzdata-verification-2026-12-30.md
  hfsplus-usb-feasibility-2026-12-30.md
  kisu-update-feasibility-2026-12-30.md
  kisu-bench-test-plan-2026-12-30.md
  external-carplay-lab-assessment.md
  carlink-entrynav1-build-plan-2026-12-30.md
  entrynav1-project-review-2027-01-01.md
  android-auto/
    README.md
    entrynav1-android-auto-avenues-2027-01-02.md
    entrynav1-android-auto-hardware-test-plan-2027-01-02.md
    entrynav1-android-auto-car-test-matrix-2027-01-02.md
  carplay/
    README.md
    entrynav1-carplay-next-actions-2027-01-02.md
  live-evfs-run-2027-01-01.md
  live-root-audit-2027-01-01.md
  private-backup-2027-01-01.md
  system-architecture.md
  xander-on-car-update-2027-01-01.md
  artifact-request-130.026.001.md
  research-log.md
tools/
  evfs_patch_builder.py
  evfs_restore_kit.py
  hu_direct_probe.py
  analyze_aa_h264_dump.py
  lzma1_noeos.c
  render_evfs_chain.py
tests/
  test_evfs_patch_builder.py
  test_evfs_restore_kit.py
  test_hu_direct_probe.py
  test_analyze_aa_h264_dump.py
third_party/
  entrynav1-recon/
reports/
  private/            # live output; Git-ignored except for .gitkeep
```

## Tools

None of the research scripts in `tools/` flashes a unit or writes coding. The
EVFS builder there only creates an offline image file.

The [EVFS exploit-chain diagram](docs/evfs-exploit-chain.png) is regenerated
with `python3 tools/render_evfs_chain.py` (requires matplotlib).

The Android Auto H.264 dump analyzer inspects `EN1_AA_DUMP_H264` captures
without contacting a device or a network:

```sh
python3 tools/analyze_aa_h264_dump.py dump.h264
python3 tools/analyze_aa_h264_dump.py dump.h264 --require-hw
```

It reports SPS/PPS profile, level, resolution, CAVLC/CABAC and 8×8 mode
against the measured EntryNav1 hardware envelope. It is a syntax/profile
check, not proof of decoded pixel correctness.

The read-only inventory helper is the vendored, MIT-licensed
[entrynav1-recon](third_party/entrynav1-recon/README.md) script:

```sh
python3 third_party/entrynav1-recon/en2_recon.py \
  --out reports/private/en2_recon.json
```

It reads UDS DID `0xF101` through the FEM gateway and decodes the installed
SVK. It is read-only and does not code, flash or attempt SecurityAccess. Its
output contains VIN and serial numbers; keep it private.

The direct-HU probe has no third-party dependencies:

```sh
python3 tools/hu_direct_probe.py --help
python3 -m unittest tests/test_hu_direct_probe.py -v
```

It is intended for the fallback `TRACE=01` test over `192.168.0.2` with a
DUB-E100 or AX88772B adapter in the armrest USB port. It only performs TCP
connects, optional passive banner reads, one well-formed DLT version query and
passive DLT capture. See the assessment's runbook before using it.

The research comparison builder in `tools/` reproduces the second developer's
`2e575f98…` image and requires the exact stock EVFS SWFL, `python-lzo` and a
locally built `lzma1_noeos` helper (source in `tools/lzma1_noeos.c`). This is no
longer the implementation builder; the implementation uses BimmerSLO v1.0.0's
latest builder. The research tool does not read an L3 key, contact a vehicle or
perform a flash:

```sh
cc -O2 -o tools/lzma1_noeos tools/lzma1_noeos.c -llzma
python3 tools/evfs_patch_builder.py \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --output /path/to/swfl_00002465.patched.bin
```

On macOS with Homebrew liblzma, add `-I/opt/homebrew/include -L/opt/homebrew/lib`
to the compile command. The builder needs `python-lzo` in the active Python.

With that toolchain it reproduces the second-car hardware-tested image
byte-for-byte: SHA-256
`2e575f982bf8b8fefec95e281eeb349b870976d2b8a36bcec97061c99136eaf2`. Still
verify the printed hash, and do not flash the daily car. For the implementation
flow, [entrynav-ssh/README.md](entrynav-ssh/README.md) documents BimmerSLO's
latest builder and the online `130.026.001` workflow.

The read-only restore-kit checker validates the exact stock EVFS and a private
pre-flash coding backup, including its manifest, NCD/CPS lengths, reconstructed
`/coding` files, F101 snapshot and F15A presence. It reads no keys and performs
no flash or coding write:

```sh
python3 tools/evfs_restore_kit.py \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --coding-backup /path/to/private/backup-directory
```

The flash and coding-write steps remain separate, private, bench-only actions.
The [restore method](docs/evfs-stock-restore-2026-12-30.md) explains the safe
order and the still-open SVK repair.

## Credits

| Contribution | Credit |
|---|---|
| EVFS direct-flash research, `debug_mode_manager` patch, raw-UDS client and EVFS builder for EntryNav1 `130.026.001` | [BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) (MIT) |
| Public 110.x hardware teardown, FIS/firewall/CAFD analysis, issue-thread findings and the 130.x cross-check | [XanderSDK33](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering) and contributors |
| Second-car EVFS workflow and image-consistency findings, per-car F15A, voltage gate, residual-mode cleanup, finalize and coding backup/restore | [lerngaertenforchheim](https://github.com/lerngaertenforchheim), used with permission |

## Data handling

Do not commit VINs, serial numbers, raw vehicle captures, credentials,
coding/FA/SVT backups, PSdZData, downloaded BMW update archives or extracted
proprietary firmware. Those belong in the ignored `reports/private/` or in a
separate offline analysis workspace. Public write-ups should contain only
sanitised observations, component identifiers and hashes.

SecurityAccess private keys—including `l3_00001ABA.py` and any `l3keys/`
directory—must stay in ignored private storage or outside this repository.
`.gitignore` excludes `l3_*.py` and `/l3keys/` as a backstop, but never rely on
that alone: check the diff before every commit.

The second-car handoff archive also contains private keys, a root credential,
vehicle identifiers and vehicle-specific coding. Its extracted copy is only
under ignored `reports/private/`; do not publish the archive or raw contents.
The 130.x root credential was later posted openly in Xander's issue #1; this
repository still does not reproduce it, because it is not needed to document
the method and would be copied into every clone.

The project is unaffiliated with BMW, Magneti Marelli, NVIDIA or the authors of
the third-party research linked from the assessment.
