# Android Auto upstream refresh before the first car test

**Date:** 2027-01-02

**Scope:** public GitHub state checked after the P0 real-phone capture and
before the first physical Android Auto session. This was a documentation and
read-only review: no car, head unit, phone, network or USB action was
performed.

**Decision:** no change to the direct Android Auto client, the test kit or the
[P1 procedure](entrynav1-android-auto-hardware-test-plan-2027-01-02.md).

## Primary repositories

| Repository | Current reference | Finding |
|---|---|---|
| [`SirNumb/entrynav1-android-auto`](https://github.com/SirNumb/entrynav1-android-auto) | main `d8a035fe`; `v0.1.1-alpha` | No new commits, release or merged PR since P0. [PR #3](https://github.com/SirNumb/entrynav1-android-auto/pull/3) (fatal-signal reporting) is still open and is not in the release. |
| [`SirNumb/IDEmu`](https://github.com/SirNumb/IDEmu) | main `05ea53b` | Unchanged. The P0 builder compatibility patch for ubi-reader 0.8.12 is still local, not upstream; it is not part of the car test. |
| [`entrynav-dev/entrynav1-carplay`](https://github.com/entrynav-dev/entrynav1-carplay) | main `d6b19a0` | No new commits. Issues #6 and #7 are discussed below; PR #2 and the separate CarPlay work remain outside this AA session. |
| [`Tsherkin/bmw-entrynav-android-auto`](https://github.com/Tsherkin/bmw-entrynav-android-auto) | main `66fb75ee` | Unchanged offline/emulated AA reference. It has no new physical-car result. |
| [`XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering`](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering) | main `a78037e` | Unchanged since the previous review. No new AA-controlled-car evidence or public AA module. |

Fork checks found no changed AA implementation: the sampled IDEmu forks were
at the earlier `6f07800`, and the new or existing AA forks checked were at the
same `d8a035fe` main head. No new native EntryNav1 AA receiver or release was
found.

## New activity

### Android Auto issue #4: non-nav 130.008 SWFL set

[SirNumb issue #4](https://github.com/SirNumb/entrynav1-android-auto/issues/4)
asks how to build IDEmu for a non-navigation F20 on `130.008`, where the HMI
package is reported as `0000225D` rather than the `0000225e` used for the
maintainer's tested `130.026.001` baseline. It also asks whether the builder
version-gates those SWFLs and how to obtain matching firmware legitimately.
At this scan it had no comments or answer.

This does not match the target car or the P0 environment. The target is on
`130.026.001`, and P0 was built from the four `130.026.001` SWFLs
`00002465`, `00002466`, `0000225e` and `0000225f`. The report is a useful
warning against applying that SWFL set to a different non-nav unit, not a
change to this car's test.

### CarPlay issues #6 and #7

- [Issue #6](https://github.com/entrynav-dev/entrynav1-carplay/issues/6) is an
  offer of F46 non-navigation `130.026.001` testing. It reports no CarPlay
  result.
- [Issue #7](https://github.com/entrynav-dev/entrynav1-carplay/issues/7) is an
  F48 `130.006.007` owner observing stock USB music playback, album art and
  iDrive track control with Bluetooth off. That is the factory USB media
  function, not wired CarPlay, and it does not establish anything about AA or
  the target F31.

Neither issue changes the CarPlay code or supplies AA evidence. Neither
relaxes the separate decoder and display constraints recorded for CarPlay.

### BimmerSLO v1.7.8 is EVFS/root tooling, not AA

[BimmerSLO v1.7.8](https://github.com/BimmerSLO/entrynav1/releases/tag/v1.7.8)
(main `3cdb04b4`) is now the latest release. It supersedes v1.7.7 and v1.7.6.
It saves a regular per-unlock log and, when Wireshark/dumpcap is available, a
`pcapng` trace. It retains v1.7.7's confirmation when SSH is already open and
v1.7.6's 2,043-byte UBIFS-node fix for `130_026_001`. The release still says
the head unit must first be on the matching latest I-Step and refuses a
BTLD/SWFL version mismatch.

These are improvements to the EVFS unlock and logging tool. Nothing in the
release changes the AA client, its protocol stack or its decoder. The
[white-screen/boot-loop issue](https://github.com/BimmerSLO/entrynav1/issues/4)
remained open with no confirmed root cause at this scan; its latest activity
was an E-Sys capture supplied for analysis. That is a caution for any
root/flash work, not an AA result.

The target car is still recorded in field mode with OBD SSH/DLT closed, the
original 96 rule restored and the KISU USB hook removed. v1.7.8 does not make
debug-root restoration unnecessary and does not change that separate
procedure. Do not add an EVFS flash to the AA session merely because a newer
unlock release exists.

### entrynav-tools app manager

`entrynav-tools` main `b5b06ec` adds the experiments described in
[`entrynav-appmgr`](https://github.com/entrynav-dev/entrynav-tools/tree/main/appmgr).
It is an unsigned root-side installer for HMI-plugin packages only. It needs
existing root, its persistent-load and reboot behavior are unverified, and it
does not install or launch the direct AA client. It is therefore excluded
from P1. The [app packaging plan](../../apps/README.md) already keeps app
installation outside the first `/tmp` AA smoke test.

## Car-test effect

- The P1 binaries and kit are unchanged. The kit's checksums all verify and
  the repository's 26 tests pass, including the real-phone SPS/PPS fixture.
- The session remains the `v0.1.1-alpha` software/hardware comparison in the
  P1 plan. No new binary is available, and none of the new upstream activity
  supplies a physical USB, NVOMX or display result.
- Restore debug root by the previously established, live-tested route and
  keep its restore plan. That is separate from the AA run. The AA run itself
  still stages only under `/tmp/aa-test/`, performs no flash and installs no
  HMI plugin or service.

The [hardware test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md)
and [car-validation matrix](entrynav1-android-auto-car-test-matrix-2027-01-02.md)
are unchanged.
