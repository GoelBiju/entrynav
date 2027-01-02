# EntryNav1 CarPlay / Android Auto project review

**Snapshot:** 2027-01-01 (Europe/London)

**Updates later on 2027-01-01:** Android Auto merged PR #2 and published
`v0.1.1-alpha` (main `d8a035f`); at that checkpoint it still had no
physical-car or real-phone result. The CarPlay code moved to
`entrynav-dev/entrynav1-carplay` (the
former `lerngaertenforchheim` URL returned 404 when checked), reached
`6b4a4f4`, and recorded a new live-car test. The new decoder produced a clean
20 fps picture with working input for about 45 minutes, but audio is still
silent and higher frame rates are not usable. Both updates are reflected
below.

**2027-01-02 update:** the CarPlay repository is now
`entrynav-dev/entrynav1-carplay` and is at `d6b19a0`. A short live run on the
same F31 demonstrated **audio, responsive volume, moving video and working
iDrive input together** for the first time (15 fps, two decoder threads).
The remaining run-level limits and the unpublished helper code are described
in the [2027-01-02 section](#2027-01-02-best-run-all-four-functions-together).
The earlier “silent audio” statements in the dated 2027-01-01 material are
historical. A prioritized checklist is in the
[next-actions document](carplay/entrynav1-carplay-next-actions-2027-01-02.md).

**Later 2027-01-02 correction:** for the Android-first goal, the owner
excluded any solution that requires buying an adapter, MMI box or extra
screen. CCPA/Carlink is therefore reference-only, not a recommended fallback.
The earlier statement that no public original-HMI EntryNav1 emulator was
verified is also superseded: `SirNumb/IDEmu` now has a public EntryNav1 fork
based on user-supplied firmware, reports the stock HMI running in QEMU, and
the author reports a real Android phone session against it. Physical-unit
USB, decoder, ALSA and display timing remain unproven. See the
[Android Auto avenues analysis](android-auto/entrynav1-android-auto-avenues-2027-01-02.md).

**2027-01-02 P0 result:** our IDEmu run with the current `en1_aa` release
and a real Samsung SM-S928B (Android 17, Android Auto 18.2.664664-release)
captured H.264 **Baseline Profile 3.1, 800×480, CAVLC, no 8×8, no B frames**
(1,476 picture starts; ffprobe agrees). The AA map/music UI was visible on the
emulated HMI and the stock menu returned on stop. This is real-phone/emulated
HMI evidence; physical USB, NVOMX, audio and car display remain untested.

**Scope:** the repositories identified as the primary projects:

- `SirNumb/entrynav1-android-auto` (Android Auto);
- `entrynav-dev/entrynav1-carplay` (wired CarPlay; the current repository.
  The former `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` URL returned 404 at
  the latest check, but its newer commits are now in `entrynav-dev`);

plus the broader offline set:
`Tsherkin/bmw-entrynav-android-auto`,
`mathisverleye02-arch/MINI-EntryNav1-CarPlay`,
`alpgucuk/entrynav1-surface-adapter`,
`brobaini/entrynav1-carplay-lab`,
`mahmoodali-01/entrynav1-carplay` and
`SimonRenggli1/entrynav1-carplay`.

Evidence labels used below:

- **Physical-car report** — the author reports a test on a real head unit;
  raw evidence is private or not published.
- **Offline result** — PC/QEMU, generated input or a synthetic peer; not a
  vehicle result.
- **Code/review finding** — read from source, documentation or an open
  issue/PR; no hardware execution implied.
- **Not demonstrated** — no public evidence found in this snapshot.

## Verdict

The broad direction is right, but the claim that the two primary projects are
already “tested and valid” needs narrowing.

1. **CarPlay has now demonstrated all four core functions together, in a
   short live run.** On 2027-01-02 the F31 LCI 2018 (`130.026.001`, 800×480)
   played audible audio, responded to the volume knob, showed moving video
   and accepted iDrive input at the same time. The reference setting was
   15 fps, two decoder threads, ALSA/JACK audio, the AuxIn 24.0C replacement
   with its F4/CM chain, and the RHMI proxy plus persistent E5 controller
   bridge. The tester called it not completely fluid but the best attempt so
   far. The run lasted about four minutes and decoded 858 frames. It is not
   a finished system: the replacement source and big-endian bridge used for
   the run are not published in the repo, the public audio tools still use
   the old little-endian layout, the chain is non-persistent, details such
   as a CM table transition are unexplained, and voice/prompts/calls, long
   sessions, camera priority and other units remain untested. On 2027-01-01
   video alone had already run cleanly for about 45 minutes at 20 fps/2 with
   no audio.
2. **There is no real-car Android Auto result in the primary AA repository.**
   Its PC/QEMU/IDEmu work is substantial as an architecture and test vehicle.
   PR #2 — fixing the NEON build, USB, audio and picture-handling defects —
   was merged on 2027-01-01 and `v0.1.1-alpha` was released. The README now
   states plainly that USB, the Tegra 2 decoder, ALSA, the microphone, the
   LayerManager picture and a real phone are not yet confirmed on a head
   unit. The release is a better bench-test candidate, not a car-ready build.
3. **The public GPL CarPlay core and the physical-car result are two different
   routes.** The actual car video used a third-party native 130 daemon and
   HMI plugin that are not in the repository. The public EntryNav1 HAL for the
   GPL `entry-carplay` core exists and has host tests, but has not been run
   end-to-end on a unit. It is still the cleanest open-source base.
4. **The main unsolved problem has moved from boot/access to vehicle
   integration.** Both CarPlay and Android Auto now reach the question of
   getting video, audio and input through the stock display/audio/control
   stack. Audio routing through vMOST and safe yield to the camera/warnings
   are the common blockers.

## Status matrix

| Repository | What it is | Strongest evidence | Current limit |
|---|---|---|---|
| `entrynav-dev/entrynav1-carplay` | GPL-3 source for wired CarPlay on 130.026.001; current repository | **Physical-car report (2027-01-02):** audio, responding volume, moving video and iDrive input together for ~4 min at 15 fps/2 threads on one F31. **2027-01-01:** clean video/input for ~45 min at 20 fps/2 with audio null | AuxIn 24.0C replacement and big-endian bridge used in the best run are not in the repo; public vmost_bridge still old LE; non-persistent; 4 min only; not completely fluid; CM-table transition/open points; proprietary daemon/HMI plugin missing; no voice/calls/camera validation |
| `SirNumb/entrynav1-android-auto` | Source mostly Unlicense (the `micro_aap` dependency is GPL-3.0), native C Android Auto client and QEMU/IDEmu setup | **Emulated HMI with real phones:** the author reports a Galaxy Z Flip5 IDEmu session; our P0 with a Samsung SM-S928B and AA 18.2.664664-release showed the map/music UI and captured Baseline Profile 3.1, 800×480, CAVLC, no 8×8/B frames. PR #2 merged, host tests and `v0.1.1-alpha` binaries published | **No physical head-unit result.** Real USB AOA, T20 NVOMX, ALSA/vMOST, microphone, live LayerManager, camera and timing remain untested; QEMU/IDEmu scripts were not checked in PR #2 |
| `Tsherkin/bmw-entrynav-android-auto` | Conservative offline native AA receiver | PC and public ARM QEMU: encrypted session, 60 generated frames, input/focus/shutdown | Synthetic peer; no live phone, stock display, audio or vehicle |
| `mathisverleye02-arch/MINI-EntryNav1-CarPlay` | CarPlay protocol/authentication lab for 000019F7 | Real iPhone reached the CarKit authentication-certificate request; ARM/QEMU USB/video tests | No certificate supplied, no projection; paused; do not transfer to the 00001703/000019FA branches without checking |
| `alpgucuk/entrynav1-surface-adapter` | RGBA-to-surface adapter with ILM/EGL seam | Host trace and external-plugin conformance; open review fixes | No real EntryNav1 HMI, no live LayerManager IDs; not hardware tested |
| `brobaini/entrynav1-carplay-lab` | Offline CarPlay media/session simulator | Synthetic replay, session lifecycle and malformed-input tests | No installer, phone, USB backend or vehicle; no new production path |
| `mahmoodali-01/entrynav1-carplay` | F48 research, CCPA receiver simulator and HMI maps | C++ simulation, protocol tests, package/dependency maps | Not installable, no real hardware; its issue #2 now also hosts a report of a separate original-HMI QEMU boot |
| `SimonRenggli1/entrynav1-carplay` | 40-function mock HAL around the GPL `entry-carplay` core | Host tests; ARM hard-float core link, reproduced locally | Mock only; never ran on a unit |

## Primary CarPlay repositories

### Current repository and the former second copy

`lerngaertenforchheim/ENTRY_NAV1-CARPLAY` and
`entrynav-dev/entrynav1-carplay` share the same first three commits
(`cafc7dc`, `dc42d84`, `755a13f`).

- `entrynav-dev` stops at `755a13f` (2026-12-31 03:19 CET).
- `lerngaertenforchheim` continues with `97f7d7b`, `14e062f` and `64275dd`
  through 2026-12-31 12:15 CET.

At the previous review, `lerngaertenforchheim` was the technical head and
`entrynav-dev` was the earlier publication with active community issues. On
2027-01-01 the `lerngaertenforchheim` URL returned **404**. Its commits
through `64275dd` have since appeared in `entrynav-dev`, which advanced
through `6b4a4f4` and is now `entrynav-dev/entrynav1-carplay` at `d6b19a0`
(2027-01-02 02:21 CEST). The history in this repository adds:

- a curated, sanitized knowledge archive under `research/` (1,067 imported
  files, about 12.84 MB, plus manifest and notes);
- the updated live test results (`6b4a4f4`), plus refreshed archive manifests.
- further audio-routing research and the **2027-01-02 best-run record**,
  where audio, volume, picture and input worked together.

The curated archive includes reports, historical docs, findings, selected
logs and references. It excludes firmware, raw binaries/captures, credentials
and keys according to its own sanitization report; we did not independently
audit every file. The canonical technical summary remains the root README and
[`docs/TEST-STATUS.md`](https://github.com/entrynav-dev/entrynav1-carplay/blob/main/docs/TEST-STATUS.md).
The GitHub description still says “Here we got CarPlay working finally”,
which means video in an older and now a newer build, not audio or a complete
product. The README is the reliable status.

### What the physical-car report actually establishes

The reported target is a 2018 BMW F31 LCI with HU_ENTRYNAV, SW
`130.026.001`, an 800×480 display and root SSH. The chain reported on the car
is:

1. a **third-party native 130 CarPlay daemon**, patched at specific binary
   offsets (OMX ABI, input buffers, 4 MB outputs and `maxFPS`);
2. a **third-party 130 HMI plugin** that gives CarPlay a screen and input
   route;
3. an open-source `libnvomx.so` shim and a soft-float `h264sb` helper using
   FFmpeg 7.1.1 to replace the stock NVIDIA decoder, because the tested stock
   path produced black frames for the iPhone's High Profile 3.1 stream;
4. a vMOST/RHMI bridge for controller input and temporary IPv6 rules for the
   AirPlay connection.

The important positive result is that **a real iPhone's CarPlay picture
reached the real HMI/display on that one unit**. The necessary HMI plugin and
daemon are not in the repository, so this is not a self-contained
reproduction. The run is an author report; raw logs, clips and frame dumps
remain private and have not been independently reproduced here.

The earlier live run (older decoder build) listed these qualifications:

- older decoder build, visible H.264 artifacts;
- no audio;
- high latency;
- frequent session resets/crashes, often correlated with the Blitzer
  speed-camera app auto-starting over CarPlay (cause not isolated);
- occasional head-unit reboots during audio experiments;
- not persistent (staged under `/tmp`), no integrated service or permanent
  firewall rule.

### New live test: 2027-01-01

The new framed-helper decoder (P0 flush-race fix included) was tested on the
same F31 for about 45 minutes across several video runs. MFi authentication,
AirPlay, `CarPlayStartSession`, the HMI plugin and live video all came up.
The daemon ran with `--vmost-mode none`, so controller input only reached it
through `rhmi_proxy` and `vmost_bridge`; without those, the picture was
visible but not controllable. Pairing state survived daemon restarts within
that boot.

| Video setting | Result |
|---|---|
| 20 fps / 2 threads / audio null | Clean picture and working input; not fluid for animations; the only usable setting |
| 25 fps / 2 threads | User-visible artifacts and stuttering; trace backlog up to 17 frames |
| 30 fps / 2 threads | Backlog up to 19 frames; order-latency p95 about 899 ms; unsuitable for low latency |
| 30 fps / 3 threads | No initial picture; helper produced no outputs at first |
| 20 fps / 1 thread | Severe reference-picture errors and large artifacts |

The best run (20 fps/2) showed 3,528 non-config inputs and 3,525 outputs over
218.2 s, with a maximum shim backlog of 15 frames and order-latency p50/p95 of
63/202 ms. Those figures are shim/decoder approximations, not end-to-end
display latency. During the ~45-minute test the head unit uptime ran from
1030.83 s to 3754.64 s without a reset or reboot; the Blitzer speed-camera
trigger was not deliberately retested. The test ended with the plugin
removed, HMI and ceconn active, USB firewall rules removed and the `/tmp`
staging left until the next reboot. No flash, coding, or `vmost-mode auto`
was used.

The project's original offline evidence for this decoder remains valid
(9/9 host helper groups, 4/4 shim self-tests, 60/60 QEMU frames matching a
validated hash, flush/mid-GOP tests, maxFPS boundary tests, 26/26 audio
bridge checks). The new live run adds the missing real iPhone/glibc/HMI
confirmation, while limiting the result to one unit, one phone and ~45
minutes.

### 2027-01-02 best run: all four functions together

A short live run on the same F31 on 2027-01-02 (02:07:45–02:11:44 CET)
produced audible CarPlay audio, a responding volume knob, a moving CarPlay
picture and working iDrive input **at the same time**. The tester rated
fluidity as “not completely fluid”, but clearly the best run so far. It ran
at 15 fps with two decoder threads and decoded 858 frames. The run is an
author report; raw logs and screenshots remain outside the public tree.

Configuration and observed results:

- daemon with the maxFPS patch, 15 fps, two decoder threads, ALSA/JACK audio,
  `--audio-main dev_a4a`, `--audio-alt null`, `--audio-mic dev_mic`,
  `--vmost-mode none`;
- a new **AuxIn 24.0C replacement** in FBlock `0x24`, CM build of connection
  `0x0100`, F4 CreateConnection, SourceActivity and
  F4 PhysicalAllocateEvo;
- JACK connections `J_a4aP.out_000 -> system:playback_2` and `out_001 ->
  system:playback_1`; the channel order is reversed from the naive
  expectation and still needs a left/right test;
- iDrive input through `rhmi_proxy` plus a persistent big-endian
  `vmost_bridge_be` feeding physical E5 events into the RHMI FIFO;
- six 800×480 screenshots across three phases showed the Apple Music
  selection moving on controller input, the playing track progressing and
  two Home screens; changed-pixel shares were 7.4%, 10.2% and 36.7%;
- cleanup left HMI/ceconn active, the two stock `mm_auxin_usb12` processes
  running, the plugin removed, no test processes and the CM table restored.

The audio conclusion changed materially from the earlier report:

- **The earlier `ErrorAck 0x09` was a test error.** F4 service payloads are
  big-endian; the first bridge encoded source 30 as `0x1e00`. With big-endian
  payloads, Evo allocation works and the manager connects JACK itself.
- The stock `vmostAuxInUSB` refuses CM allocation for source 3 because an
  iPhone in CarPlay USB configuration 5 is not classified as an Apple USB
  accessory. A replacement source for FBlock `0x24` instance `0x0C` was
  required to answer the AuxIn/F4 sequence.
- The earlier `0x0088`/`0x008C`/`0x008D` connection attempts were RSE_USB,
  not A4A. The real A4A connection `0x0100` reaches the AuxIn source and
  fails there until the replacement is used.
- The AudioProcess/DSI focus path is not part of this working run.

There are now two critical reproducibility gaps:

1. **The live helper code is not in the public repository.** Search of the
   tracked tree finds no `auxin24c`, `vmost_auxin_source`, `test_auxin_24c` or
   `vmost_bridge_be`. The best-run document places the implementation under
   a private working-path `tools/auxin24c/`; the latest commits add only docs
   and knowledge files.
2. **The committed bridge is not the one used live.** `decoder/tools/vmost_bridge.c`
   still uses the old little-endian F4 layout at address 0 and does not
   register the F4.01 shadow. Its 26/26 offline tests encode that old model.
   The tested run used the newer big-endian bridge with address `0xffff`.
   The public docs acknowledge that correction is still needed.

Thus the result is a strong feasibility milestone, but a fresh checkout with
the public tooling cannot reproduce the best run. The proprietary daemon/HMI
plugin bundle remains a third missing dependency.

Open items from the best-run record:

- The CM table entry `0x0100` was present after the build, then appeared as
  `0xC7` status 0 after the listening window even though the helper saw no
  DeAllocate/RemoveConnection; HMI still showed source 55 and JACK remained
  connected. This needs explanation before installer release.
- The CM build produced two ResultAcks; the second is unexplained.
- Smoothness/latency is not optimal. Next candidates are 20 fps/2 threads,
  20 fps/1 thread with low-delay mode, end-to-end input-to-picture latency
  measurement and avoiding the earlier ALSA/video contention that produced
  artifacts at 20 fps/2 and 15 fps/2.
- Pairing was lost on the preceding HU reboot and the Trust dialog had to be
  confirmed again; the state lives under `/tmp`.
- The Auto-Connect HMI menu option needs a clearer state-displaying switch.
- No long-term run, reverse-camera/warning test, other phone/unit test or
  persistent service was part of the best run.

Independent community activity arrived with the run: issue #4 reports an
independent F34 offline ARM display test and a 60/60 byte-exact reproduction
of the public `h264sb` helper, including two stale-generation frames that the
consumer correctly discarded. Issue #5 offers another offline OpenH264
decoder pipeline. Neither has a live CarPlay result. These are useful
validation offers and should be turned into reproducible tests.

### Audio and stability before the 2027-01-02 run

This subsection records the 2027-01-01 position; its “no audio” conclusion is
superseded by the best-run result above. It remains useful for understanding
the routing and decoder history.

The current audio analysis records:

- 16-bit stereo LPCM, no AAC/Opus in the path (per this project's capture);
- a 44.1 kHz JACK/ALSA sink while the source rate still needs live capture;
- a resampler that is linear 16-bit interpolation, not transparent;
- no working volume binding through AudioProcess/HMI A4A focus;
- the `vmostFblockRegister`/vMOST source-registration path is not wired for
  this use, and AudioProcess-DSI IDs are candidates, not live-validated;
- on 2027-01-01 the bridge reached the AudioRoutingManager only after the F4
  target address was changed to `0xffff` and F4 shadows were registered, but
  both direct `PhysicalAllocateEvo` and legacy `PhysicalAllocate` returned
  `ErrorAck 0x09`; no `J_a4aP`→`system:playback_*` JACK connection was made.
  The A4A source appears not to be registered in the routing manager;
- no focus helper has been built, and the AudioProcess/DSI focus path is still
  unimplemented. The Issue #1 alternatives (A2DP loopback, D-Bus
  registration) have not been tested.

Consequently, audio is not a small tuning issue. It is the main unresolved
integration task for this route. Video now works at a clean but low frame
rate, and no reset/reboot was seen in one 45-minute session; sustained
stability and smooth animation are still open.

### The open-source `carplay-en1` route

The same repository contains
[`carplay-en1/`](https://github.com/entrynav-dev/entrynav1-carplay/tree/main/carplay-en1)
— an EntryNav1 hardware layer for the upstream GPL `entry-carplay` core:

- `en1_display.c` starts GStreamer 0.10's
  `fdsrc ! nv_omx_h264dec ! nv_gl_eglimagesink` on X11;
- `en1_touch.c` maps evdev touch events;
- `cp_knob_evo.c` is the upstream controller code with the EN1 vMOST socket;
- ALSA and vMOST audio-source modules are still the EntryNav2 versions.

This is important because it is the first public, concrete EN1 HAL for the
GPL core. However, its own README says it is **not** the chain that produced
the reported video (old or new). It builds and passes host tests, and the replacement
display/touch code was exercised only partially on a unit. The earlier native
payload had a NEON crash; a NEON-free build passed the Apple chip probe, but
clip visibility was not confirmed while the backlight was off. This aligns
with the project's own note that the native `carplay-en1` route has not run
end-to-end.

Two useful code facts came from community review on the older repository:

- an open PR fixes an evdev loop that submitted the first touch event up to
  16 times per read (the usual event packet contains several input events);
- before accepted, that fix needs porting to the newer repository. It is a
  concrete indication that the native HAL is still in bring-up.

### Third-party bundle dependency

The working software-decoder route requires components excluded from the
repository:

- the original 130 daemon (hash prefix `43546736…`), later patched;
- the 130 HMI plugin (`libEntryNavCarPlay.so`);
- `EntryNavCarPlay.manifest` and `CarPlay.xml`.

The operator must obtain these from the third-party native bundle. Their
redistribution terms are not established by the repository. This route
therefore combines GPL-3 project code with third-party binaries and
BMW-derived components; it is not simply a standalone GPL release. The
native GPL `entry-carplay` core route above avoids that dependency and is the
better clean-room target, but is less proven on the car.

## Primary Android Auto repository

### What is there

`SirNumb/entrynav1-android-auto` appeared on 2026-12-31. At the initial
review its main branch had only two commits, the last adding the Unlicense,
and tagged `v0.1.0-alpha`. The code is a native C client built around
`micro_aap`, nanopb, mbedTLS and OpenH264, plus a `--hw` variant with an
NVIDIA OMX backend. The README describes AOA 2 USB, TCP and virtio-serial
transports, async GLES rendering, 48 kHz PCM mixing/ducking, vMOST controller
input, a DLT-based menu watcher and a QEMU/IDEmu setup with host GLES
forwarding and simulated vMOST.

The project is valuable as a design and as a bundle of code for a first
head-unit experiment. Its QEMU work is real enough to be a serious testbed;
the existing HMI+QEMU work from the broader discussion shows why this can look
close to a car. But that is not the same as a physical result.

### Latest update: PR #2 merged and `v0.1.1-alpha`

On 2027-01-01 at 11:23 UTC the maintainer merged PR #2
(`cars-done`, head `3b68da4`) as main `d8a035f` and published
`v0.1.1-alpha`. The release contains rebuilt `en1_aa`, `en1_aa_hw` and
`en1_aa_menu` assets.

The merged change is substantial:

- **Build correctness:** target flags now build with
  `-mcpu=cortex_a9-neon-d32`; `build_aa.py` checks the generated assembly and
  refuses a build containing NEON. The README warns that the old
  `-mfpu=vfpv3-d16` flag made Zig emit NEON code.
- **USB:** the AOA implementation now uses usbfs URBs instead of the lossy
  timed `USBDEVFS_BULK` path, avoids asking unrelated devices such as hubs,
  storage, headsets and iPhones to switch accessory mode, ends cleanly on
  unplug, and supports reconnect.
- **Audio/picture:** ALSA device probing now works without an explicit
  `EN1_ALSA_DEV`, the mixer has its own thread, hiding the picture no longer
  waits on the decoder, and slow decode drops frames/requests a keyframe
  instead of blocking sound and input.
- **OMX/TLS/lifecycle:** buffer ownership and the 32-buffer limit were
  corrected; TLS no longer loops when the output buffer is full; the main
  loop ends when the phone leaves or stops answering.
- **Usability and safety additions:** `--reconnect`, `--background`,
  `--menu hide|home`, `--ctl <path>` with `show/hide`, `car on|off`, `audio`,
  `night`, `key`, `rotary` and `status`; a control socket only the launching
  user can open; microphone input behind `EN1_ALSA_MIC`; a restart-limited
  start script; a read-only unit probe; menu watcher fixes.
- **Tests:** about 2,000 lines of new host tests under `tests/`, with fake
  usbfs, ALSA, ILM/EGL/GLES, NVOMX, vmostctl, DLT and a scripted phone. The
  PR reports the suite passing with address, undefined-behaviour and thread
  sanitizers, and both ARM binaries plus the menu watcher building without
  NEON. One test can run the real `micro_aap`, mbedTLS and OpenH264 against
  the scripted phone.
- **Documentation:** the README now starts with a clear state box saying the
  code is developed on a PC and USB, the Tegra 2 decoder, ALSA, microphone,
  real LayerManager picture and a real phone are not confirmed on a
  head unit. It also separates actual current numbers from earlier-build RAM
  measurements and dispels the previous contradiction about the hardware
  decoder being both present and “planned”.

We independently checked the three `v0.1.1-alpha` release assets: their
SHA-256 values match the GitHub release metadata, they are 32-bit ARM
hard-float ELF files using the `/lib/ld-linux-armhf.so.3` interpreter, and
their only dynamic dependencies are libc, libpthread, libdl and librt.
`en1_aa`/`en1_aa_hw` reference GLIBC symbols only through 2.10 and
`en1_aa_menu` through 2.7, both within the EN1 glibc 2.15 runtime. This
validates the package ABI, not its behaviour on a head unit.

The PR's own testing checklist is the important boundary: host tests and
Zig/NEON checks are checked; **the QEMU/IDEmu scripts in `scripts/` are not
checked**, and real USB, `libnvomx`, ALSA, LayerManager and a real phone are
all unchecked. The release therefore reduces the known software defects but
does not add a physical-car result.

There is also an open PR #3 from the same reviewer (created 2027-01-01 at
14:22 UTC) adding async-signal-safe crash reporting for `SIGSEGV`, `SIGILL`,
`SIGBUS`, `SIGFPE` and `SIGABRT`. It includes host tests and was PC-only at
the time of writing; it is not merged.

### Why it is still in the prototype column

There are several independent reasons to keep it in the prototype column:

1. **No physical-car result is published; the real-phone evidence is
   emulated.** The repository describes how to run it on a real unit. The
   public evidence is an author-reported real Samsung phone session against
   IDEmu; the tests and measurements remain from the PC/QEMU/IDEmu
   environment. The Android Auto developer server over ADB and
   `virtio-serial` is specifically an emulator route.
2. **The remaining hardware questions are large.** Real USB AOA against an
   Android phone, the NVIDIA OMX decoder path, ALSA output/microphone,
   LayerManager surface presentation and real-phone negotiation have never
   been run on an EN1. The QEMU/IDEmu scripts in this repository are also
   listed as unchecked after the merge. Passing stand-in host tests does not
   answer any of these.
3. **The build still needs external sources.** Path discovery is fixed and
   the dependencies are listed, but mbedTLS, OpenH264, nanopb and `micro_aap`
   are not in the checkout. A full build is not possible from the repository
   alone without those third-party sources.
4. **Dependency licensing now matters.** The README states that `micro_aap`
   is GPL-3.0 and that this also applies to a finished `en1_aa` that is
   passed on. The repository's own code is Unlicense; the built binary with
   `micro_aap` is not simply Unlicense-only. This is a change from the
   initial impression that the whole deliverable could be treated as
   public-domain.
5. **The car-safety integration is still incomplete.** `en1_aa` does not
   detect the reverse camera itself; it leaves the screen only when another
   program sends `car on`, and it is not known whether BMW's camera picture
   lies above surface `0xAA01`. The controller still reaches iDrive behind
   the picture, and `micro_aap` announces only some keys and has no phone
   “goodbye” call.
6. **The described platform hooks are not all established.** The project's
   maintainer correctly notes in issue #1 that stock EntryNav1 has no
   `sd-bus`, no `bluetoothd`/`org.bluez` service and a Harman WiCoME
   Bluetooth stack. The proposed ALSA `dev_a4a`/`TDM` bypass still has to be
   proven on the real vMOST/audio routing, the same gap as CarPlay.

The most defensible description after the latest merge is therefore: **an
ambitious, substantially hardened Android Auto client and QEMU+IDEmu
bring-up kit whose first real-head-unit test is still ahead of it**. It is
now a much better candidate for a bench test, not a working install.

## Broader offline set

### Tsherkin — conservative native Android Auto receiver

This is the more disciplined offline Android Auto project. It supplies a
receiver, generated peer, media primitives and tests. The PC and public ARM
QEMU runs decode 60 generated 800×480 frames with I420 hashes matching an
FFmpeg reference, exercise three input events, focus replies and encrypted
shutdown. Its phone tools test USB selection and protocol parsing with
mocks. It explicitly says no verified phone session, stock display/audio/input
integration, SSH/launch path or vehicle deployment exists. It is GPL-3.0+
except external SDKs and is useful for protocol regression tests and for
comparing the quality bar against SirNumb's claims.

### Original-HMI QEMU report

**Update 2027-01-02:** this subsection records the separate `cemck` report.
Since it was written, SirNumb published the EntryNav1 fork of IDEmu at
`05ea53b` (documented in `docs/ENTRYNAV1.md`). That public environment uses
user-supplied 130.026.001 SWFLs, runs the stock `HmiMain3D`, supplies
GL/ILM/vMOST shims and is the environment behind the real-phone Android Auto
report above. It is an important new emulation baseline but still does not
validate physical USB, audio, display timing or camera behavior.

The entry-carplay/HMI collaboration in issue #2 of
`mahmoodali-01/entrynav1-carplay` contains a new first-hand report from
`cemck` that is not yet a published repository:

- a full-system QEMU Tegra2 environment based on a patched
  `digetx/tegra2_qemu`, with two Cortex-A9 cores, 1 GiB RAM and a `tegra2-qemu`
  machine;
- a public Arch Linux ARM kernel, a Debian armhf initramfs and a
  VirtIO read-only ISO of five matching `130.016.001` packages (the stock
  HmiMain3D, libraries, Lua and assets);
- D-Bus, offscreen Xorg, DLT, vMOST with a dummy plugin, LayerManagerService
  and the original HmiMain3D in the guest;
- the optional modified HMI/CarPlay development menu was left disabled for
  the baseline.

That is a notable step beyond the earlier synthetic UIs: it demonstrates
original HMI execution and a path to manipulate the stock display/controller
in emulation. Its limits are equally important:

- it is **130.016.001**, not the target `130.026.001` branch;
- the emulator changes, display adapter and controller bridge are described
  in discussion but not yet published in a repository;
- it uses an Arch/Debian host kernel and initramfs, not BMW's boot chain or
  production kernel;
- no CarPlay session, real phone, audio route or reverse-camera arbitration
  is shown;
- the emulator code still needs independent reproduction.

If that environment is published, it could let us test the display/HMI layer
and input mapping without a car. It would not validate the physical vMOST,
audio or timing problems.

### The remaining repositories

- **`mathisverleye02-arch/MINI-EntryNav1-CarPlay`** — paused, no projection.
  The real-iPhone CarKit handshake stopped at Apple's certificate request.
  Its synthetic video and ARM tests are useful evidence for media primitives,
  not for a working receiver. Its target is a 2017 MINI 000019F7; do not
  transfer branch-specific claims.
- **`alpgucuk/entrynav1-surface-adapter`** — host-tested RGBA adapter with an
  ILM/EGL and external-plugin seam. The repository states it has not touched
  a real HMI or live LayerManager. Several review issues are still open:
  padded RGBA stride, fail-closed ILM setup, a stale conformance manifest
  case and its fix PR. It is a useful component if the native overlay path
  is chosen, not evidence that the screen can work.
- **`brobaini/entrynav1-carplay-lab`** — an offline content/session simulator
  with 54 lifecycle cases, reconnect checks and synthetic media. No Android
  Auto, phone, USB backend or vehicle. Useful test vectors, not a new install
  route.
- **`mahmoodali-01/entrynav1-carplay`** — simulation-only CCPA receiver and
  static HMI/package maps. Its main branch has not changed since 23 December;
  the `entrynavlab-hmi-130-026-001` branch adds package layouts. It now
  hosts the QEMU collaboration discussion above but the code remains
  simulation-only. No release or deployment.
- **`SimonRenggli1/entrynav1-carplay`** — no activity on main since
  2026-12-19. It is the clean bridge between upstream GPL `entry-carplay` and
  an EntryNav1 mock; we verified its host tests and ARM mock build locally.
  It is not a driver, HAL implementation or car test.

## What changed since the 2026-12-30 plan

1. The previously private search for a real EN1 CarPlay result has produced a
   public, but partial, author report of video on one F31.
2. A public EntryNav1 HAL for the GPL `entry-carplay` core now exists
   (`carplay-en1/`), implementing GStreamer 0.10 display and evdev touch. It
   is isolated from the reported working chain and still needs end-to-end
   testing.
3. The H.264 High Profile problem was confirmed on the physical unit and
   led to the software FFmpeg helper. The latest best run used 15 fps/two
   threads with audio; video-only testing showed clean output at 20 fps/2
   but not at 25/30 fps or with one/three threads. Smoothness and latency
   remain active performance work.
4. CarPlay audio and volume were demonstrated on 2027-01-02 using a newly
   documented AuxIn 24.0C replacement, big-endian F4 routing, the CM
   `0x0100` build, JACK and a persistent big-endian controller bridge. The
   helper code used for this run is not yet published. Android Auto audio
   remains unproven on hardware.
5. Android Auto acquired a new, code-rich native repository, an IDEmu/QEMU
   showpiece and, after the later merge of PR #2, a materially hardened
   `v0.1.1-alpha` with host tests and an explicit PC-only state notice. It
   still has no car result.
6. Offline HMI simulation reached the original `HmiMain3D` in a separate
   `130.016.001` QEMU environment, albeit without published emulator code or
   CarPlay.
7. The CarPlay project was renamed to `entrynav-dev/entrynav1-carplay`, added a
   curated knowledge archive, and recorded the first live run with audio,
   volume, picture and input together. That result needs unpublished helper
   code and a corrected bridge to be reproducible.

## Recommended path

1. **Publish the code that made the 2027-01-02 run work, then reproduce it
   from a clean checkout.** The highest-value action is to add the AuxIn
   24.0C replacement source, its protocol/state machine and orchestrator,
   the big-endian persistent E5 bridge (`vmost_bridge_be`), and a bring-up
   script to the repository. Correct `decoder/tools/vmost_bridge.c` to
   big-endian, address `0xffff` and the F4.01 shadow, and update the 26/26
   audio-bridge tests to the corrected wire model. Until this is done the
   result is an author report, not a reproducible public path.
2. **Keep the GPL native core route as the long-term clean implementation
   and the current third-party bundle chain as the proven prototype.** The
   `carplay-en1/` HAL plus upstream `entry-carplay` is still not the chain
   that produced the working run. The third-party daemon/HMI plugin bundle
   and the new audio helper are external dependencies; obtain or reimplement
   them under clear terms. Do not install the prototype on a primary car.
3. **Treat `SirNumb/entrynav1-android-auto` `v0.1.1-alpha` as a bench-test
   candidate, not an install.** The NEON, USB, audio/picture and lifecycle
   fixes are now merged, and the release passes the package ABI check. Before
   a car, use the safe probe and a controlled test for USB/ALSA/NVOMX/
   LayerManager and a real phone. The public IDEmu fork and the author's
   real-phone emulated session reduce the uncertainty, but all physical paths
   remain unchecked. Check the H.264 profile first: Android Auto can advertise
   H.264 Baseline, which the T20 hardware decoder supports, unlike CarPlay's
   High/CABAC/8x8 stream. Camera yield, iDrive background input and volume/
   focus remain active safety/integration gaps.
4. **Do not invest in the NBT/EntryNav2 projects as port bases.** They remain
   valuable for protocol, HMI, audio and safety patterns. The direct code
   foundations are `entry-carplay` + `entrynav1-carplay`/`carplay-en1` and the
   permissive CCPA protocol. CCPA itself now contradicts the owner's
   no-new-hardware preference and is reference-only; do not buy a dongle for
   this project. Do not copy PolyForm NC code into a GPL or Unlicense project.
5. **Make the working chain reproducible and safe before adding features.**
   Reconcile the repository documentation first: the README and
   `docs/TEST-STATUS.md` still contain “no audio” and “replacement not
   live-tested” statements in their lower/historical sections that contradict
   the new top-level status; make the current state unambiguous and refresh
   the knowledge manifest for the newest live note.
   Then investigate the CM `0x0100`→`0xC7` transition and duplicate ResultAck;
   measure and improve 15/20 fps latency; verify left/right channels,
   microphone, navigation prompts and calls; test reverse-camera/PDC/warning
   priority; persistent pairing; cold-boot service and full uninstall.
6. **Work from `entrynav-dev/entrynav1-carplay`.** The old repository names
   redirect or return 404; the newer commits, live-test records and issues
   are here. Review and merge community PR #2 (evdev touch-loop fix and tool
   warnings), then use the reproducible regression cases from issues #4 and
   #5 as independent decoder validation; neither issue is a live-car result.

## Evidence source index

| Source | What was read |
|---|---|
| `entrynav-dev/entrynav1-carplay` | README and `docs/` at main `d6b19a0`, `research/knowledge/LIVE-CARPLAY-2027-01-02-BEST-RUN.md`, `LIVE-CARPLAY-2027-01-01-AUDIO-TESTS.md`, `AUDIO-ROUTING-PLATFORM-RESEARCH-2027-01-01.md`, `carplay-en1/README.md`, `NOTICE.md`, open issues/PRs, tracked-file search for the new audio helpers |
| `entrynav-dev/entrynav1-carplay` | README, history, issues #1/#3 and PR #2 |
| `SirNumb/entrynav1-android-auto` | README at main `d8a035f`, source tree, `aa/build_aa.py`, `LICENSE`, `v0.1.1-alpha` assets and their ELF metadata, PRs #2/#3, issue #1 discussion |
| `Tsherkin/bmw-entrynav-android-auto` | README, `docs/progress.md`, issue #2 |
| `mathisverleye02-arch/MINI-EntryNav1-CarPlay` | README and published scope/results |
| `alpgucuk/entrynav1-surface-adapter` | README and open issues/PR overview |
| `brobaini/entrynav1-carplay-lab` | README and scope |
| `mahmoodali-01/entrynav1-carplay` | README, issue #2 discussion including the QEMU HMI report, branch list |
| `SimonRenggli1/entrynav1-carplay` | README, `RESEARCH.md`, `ROADMAP.md`, HAL mock; local host/ARM mock build on 2026-12-30 |

No head unit, phone or vehicle was contacted for this review. No firmware,
credentials or private evidence was copied into this repository.
