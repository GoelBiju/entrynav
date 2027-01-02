# EntryNav1 Android Auto research

**Status date:** 2027-01-02. No physical EntryNav1 Android Auto session has
been recorded. The car test is prepared and deferred until the car is
available.

**Constraint:** use the existing Android phone and head unit over wired USB.
No CCPA/Carlink dongle, MMI box, extra screen or replacement head unit.

## Current position

- The target car is confirmed as the **Tegra 2/T20 family** by its live boot
  (`tegraid=20.1.4.0.0`, machine `p852`,
  `CONFIG_ARCH_TEGRA_2x_SOC=y`; see the
  [live root audit](../live-root-audit-2027-01-01.md)). Some other community
  units still have unresolved T20/T30 identification.
- **Primary implementation and upstream:** [`SirNumb/entrynav1-android-auto`](https://github.com/SirNumb/entrynav1-android-auto),
  main `d8a035f`, `v0.1.1-alpha`. It implements a small native C client with
  USB AOA, NVOMX and OpenH264 decoder builds, ALSA audio/mic handling,
  vMOST/iDrive input, menu triggering, reconnect and host tests.
- **Strongest emulated evidence:** IDEmu now has a public EntryNav1 fork with
  the stock HMI in QEMU; the author reports a real Samsung Galaxy Z Flip5
  session with Waze/Spotify and focus-ring input. This is still emulation,
  not physical USB AOA, NVOMX, ALSA/vMOST or display timing.
- **No physical AA result.** The next hardware test is the decoder/USB
  baseline; it has not been run.
- **Current design questions:** which H.264 profile the phone actually sends;
  whether the T20 hardware decoder returns correct frames; how AA video is
  presented without taking over the HMI layer; how iDrive input is isolated
  from the hidden HMI; and how AA audio joins the A4A/F4/CM/JACK route.

The no-purchase decision excludes the CCPA/Carlink adapter. It is retained
only as protocol/software reference, not as a recommended receiver.

## Start here

1. **Plan how to regain root on the car.** The last recorded vehicle state
   (2027-01-02) is field mode, OBD SSH/DLT closed, the original 96 udev rule
   restored and the KISU USB hook removed. The AA test needs the documented
   debug root state; restore it deliberately with the
   [EVFS route](../live-evfs-run-2027-01-01.md) or the
   [USB-only delivery route](../../usb-research/README.md), with a plan to
   return to field mode afterward. Do not install anything from this AA work
   on the car while doing that.
2. **If the phone and IDEmu are available, do the P0 capture first.** Run the
   current `en1_aa` release with the real phone through IDEmu, set
   `EN1_AA_DUMP_H264` and run the analyzer. This is real-phone/emulated-HMI
   evidence and may reveal whether the phone sends Baseline or High before a
   car trip.
3. **Then do the P1 decoder/USB test.** Follow the
   [first physical hardware test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md):
   hardware build first, software build separately, no `EN1_ILM_LAYER`, no
   boot service and no audio/display experiment in the same session.
4. **In parallel, ask upstream for the build source.** Request the exact
   `micro_aap` GPL source revision/archive and offer to test the current
   [PR #3](https://github.com/SirNumb/entrynav1-android-auto/pull/3) on the
   car. Without that source, external contributors can test the release and
   contribute docs/tests but cannot reliably rebuild decoder or display
   changes.

The first useful milestone is a captured real-phone profile plus evidence
that the chosen decoder did or did not return frames on the car. Display,
input, audio and safety follow in the order shown by the
[car-validation matrix](entrynav1-android-auto-car-test-matrix-2027-01-02.md).

## Documents

- [Android Auto avenues and QEMU landscape](entrynav1-android-auto-avenues-2027-01-02.md)
  — route comparison, shared CarPlay platform findings, IDEmu/EntryNavLab
  evidence and why direct wired AA is the primary route.
- [First physical hardware test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md)
  — exact decoder/USB capture commands, H.264-profile analysis, display
  caveat and go/no-go criteria.
- [Car-validation matrix](entrynav1-android-auto-car-test-matrix-2027-01-02.md)
  — ordered follow-on tests from read-only display reconnaissance through
  visible display, input, audio, lifecycle, safety and performance.
- [H.264 dump analyzer](../../tools/analyze_aa_h264_dump.py) and its
  [tests](../../tests/test_analyze_aa_h264_dump.py) — parse the stream emitted
  by `en1_aa`'s `EN1_AA_DUMP_H264` debug option and compare the profile with
  the measured EntryNav1 decoder envelope.
- [Cross-project CarPlay/Android Auto review](../entrynav1-project-review-2027-01-01.md)
  — broader repository evidence and current limits.

The transfer-only test kit (release binaries, probe, analyzer and plans)
lives outside this repository; binaries are not committed to the public
research tree.

## Upstream decision

**Use SirNumb as the primary upstream rather than starting another AA
receiver.** The remaining problems are EntryNav1 integration problems:
physical USB, decoder profile/pixels, display ownership, ALSA/A4A audio,
controller ownership, camera priority and cold-boot recovery. SirNumb already
has a small target-specific client and hooks for those areas.

[`Tsherkin/bmw-entrynav-android-auto`](https://github.com/Tsherkin/bmw-entrynav-android-auto)
is the better **offline test and pixel-oracle reference** (generated
Baseline-stream, 60-frame FFmpeg comparison, fragmented encrypted transfers,
display-focus release/reacquire), but its ARM path uses GStreamer 0.10 CPU
decoding, has no real phone or physical head-unit result, and does not
provide NVOMX, audio or EN1 display integration. It is a fallback if SirNumb
turns out not to be buildable or maintainable.

The main source-level caveat is that the AA repository references GPL
`micro_aap` under `ref_limcet/custom_ui`, but does not vendor it; the release
carries binaries only and that public path returned 404 when checked. Ask the
upstream maintainer for the pinned source revision before relying on
source-level changes to decoder/display code.

## Research record

- **2027-01-01:** SirNumb merged PR #2 and released `v0.1.1-alpha`. The
  release assets are NEON-free ARMv7 hard-float binaries for the target ABI.
  The repository still reported USB, NVOMX, ALSA, LayerManager and live phone
  behavior as unconfirmed on a head unit.
- **2027-01-02:** the public IDEmu EntryNav1 fork appeared; the stock HMI
  boots in an isolated guest and the author reports a real-phone emulated
  session. The test plan, profile analyzer, and target-decoder classification
  were added.
- **2027-01-02:** the owner narrowed the goal to no-new-hardware. CCPA was
  removed from the recommended routes. The full EntryNav-Research issue #4
  and the Tsherkin receiver were reviewed; their offline data and test
  methods were separated from physical hardware claims.
- **2027-01-02:** physical car test deferred. No car, phone or vehicle was
  contacted while preparing the plan.
- **2027-01-02:** reviewed [BimmerSLO/entrynav1#3](https://github.com/BimmerSLO/entrynav1/issues/3)
  (7 comments, no newer activity). Its original AOA/iAP2-splice and
  openauto-style proposals predate and are superseded by the direct SirNumb
  client. It confirms the maintainer's real-phone session was in IDEmu, not a
  car, and records the licence change plus Xander's request for the exact
  `micro_aap`/mbedTLS/nanopb/ILM build inputs — consistent with the source
  caveat above. Xander's proposed dual-BT and BT-A2DP loopback modules remain
  unverified add-ons; the BT-A2DP route is recorded as a possible later audio
  fallback. One discrepancy remains: a 2026-12-31 maintainer comment says a
  graceful `ByeByeRequest` is sent, while the current README and source say
  `micro_aap` has no call for it and only an incoming goodbye is observed.
  Treat clean outgoing shutdown as unverified until code or a test settles it.
- **2027-01-02:** local P0 pre-car setup reached a verified stock-HMI boot.
  The EntryNav1 image was built from the four authorized 130.026.001 SWFLs
  with the public IDEmu fork, and the unmodified `HmiMain3D` reached the
  normal 800×480 main menu. The guest contains the bundled `en1_aa` software
  build. This is emulator evidence; the real-phone capture is still pending.
  The builder also needed a compatibility fallback for ubi-reader 0.8.12,
  which renamed `process_reg_file` to `_process_reg_file`; that build fix
  should be offered upstream to IDEmu.
