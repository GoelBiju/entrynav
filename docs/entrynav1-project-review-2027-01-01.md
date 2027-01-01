# EntryNav1 CarPlay / Android Auto project review

**Snapshot:** 2027-01-01 (Europe/London)

**Scope:** the three repositories identified as the current primary projects:

- `SirNumb/entrynav1-android-auto` (Android Auto);
- `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` and
  `entrynav-dev/ENTRY_NAV1-CARPLAY` (wired CarPlay);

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

1. **There is one real, but partial, CarPlay result.** The CarPlay project
   reports visible wired-CarPlay video on one F31 LCI 2018 running
   `130.026.001` with an 800×480 display, using an older build of its
   software-decoder path. That same run had H.264 artifacts, no audio, high
   latency, frequent resets/crashes and occasional head-unit reboots. The
   newer decoder is offline-tested only. Audio, stability, persistence and
   the installer are not solved.
2. **There is no real-car Android Auto result in the primary AA repository.**
   Its PC/QEMU/IDEmu work is substantial as an architecture and test vehicle,
   but an open PR says nothing has run on a head unit or a real phone and
   reports that the current tree has critical NEON/USB/audio/picture bugs.
   The tagged binary release should not be treated as car-ready.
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
| `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` | GPL-3 source for a wired CarPlay chain on 130.026.001 | **Physical-car report:** older software-decoder build displayed CarPlay video on one F31; offline tests of the newer decoder | Video only in that run; no audio, artifacts, latency, crashes/reboots; new decoder not live-tested; proprietary bundle missing; not persistent |
| `entrynav-dev/ENTRY_NAV1-CARPLAY` | Earlier public copy of the same history, now with community issues/PRs | Same three initial commits as the CarPlay project above | Three commits behind `lerngaertenforchheim`; open PR/issue work has not been merged into the current head |
| `SirNumb/entrynav1-android-auto` | Unlicense native C Android Auto client and QEMU/IDEmu setup | **Offline:** IDEmu ARM userspace and HMI, mbedTLS/TLS, OpenH264 decoder, displays and controls up to the PC boundary; open PR's host tests | **No physical-car or real-phone result found.** Open PR identifies NEON and transport/audio/picture defects in the current main |
| `Tsherkin/bmw-entrynav-android-auto` | Conservative offline native AA receiver | PC and public ARM QEMU: encrypted session, 60 generated frames, input/focus/shutdown | Synthetic peer; no live phone, stock display, audio or vehicle |
| `mathisverleye02-arch/MINI-EntryNav1-CarPlay` | CarPlay protocol/authentication lab for 000019F7 | Real iPhone reached the CarKit authentication-certificate request; ARM/QEMU USB/video tests | No certificate supplied, no projection; paused; do not transfer to the 00001703/000019FA branches without checking |
| `alpgucuk/entrynav1-surface-adapter` | RGBA-to-surface adapter with ILM/EGL seam | Host trace and external-plugin conformance; open review fixes | No real EntryNav1 HMI, no live LayerManager IDs; not hardware tested |
| `brobaini/entrynav1-carplay-lab` | Offline CarPlay media/session simulator | Synthetic replay, session lifecycle and malformed-input tests | No installer, phone, USB backend or vehicle; no new production path |
| `mahmoodali-01/entrynav1-carplay` | F48 research, CCPA receiver simulator and HMI maps | C++ simulation, protocol tests, package/dependency maps | Not installable, no real hardware; its issue #2 now also hosts a report of a separate original-HMI QEMU boot |
| `SimonRenggli1/entrynav1-carplay` | 40-function mock HAL around the GPL `entry-carplay` core | Host tests; ARM hard-float core link, reproduced locally | Mock only; never ran on a unit |

## Primary CarPlay repositories

### Relationship between the two repositories

`lerngaertenforchheim/ENTRY_NAV1-CARPLAY` and
`entrynav-dev/ENTRY_NAV1-CARPLAY` share the same first three commits
(`cafc7dc`, `dc42d84`, `755a13f`).

- `entrynav-dev` stops at `755a13f` (2026-12-31 03:19 CET).
- `lerngaertenforchheim` continues with `97f7d7b`, `14e062f` and `64275dd`
  through 2026-12-31 12:15 CET.

So `lerngaertenforchheim` is the current technical head; `entrynav-dev` is the
earlier publication but has the active issue/PR conversation. Its GitHub
description says “Here we got CarPlay working finally”, while its README is
more accurate: video works only in an older build, audio does not, sessions
are unstable. Use the README and test-status document, not the description.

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

The same report lists the qualification:

- older decoder build, visible H.264 artifacts;
- no audio;
- high latency;
- frequent session resets/crashes, often correlated with the Blitzer
  speed-camera app auto-starting over CarPlay (cause not isolated);
- occasional head-unit reboots during audio experiments;
- not persistent (staged under `/tmp`), no integrated service or permanent
  firewall rule.

The newer framed decoder has stronger offline evidence (9/9 host helper
groups, 4/4 shim self-tests, 60/60 QEMU frames with matching hashes, flush and
mid-GOP tests, maxFPS boundary tests, 26/26 audio-bridge checks). None of it
has been run live with a real iPhone stream, the dynamically loaded glibc
shim, HMI/GLES load or the physical drivers. The project says this explicitly
in its test-status and software-decoder documents. Treat it as the next
experiment, not as a fix already observed on the car.

### Audio and stability remain open

The current audio analysis records:

- 16-bit stereo LPCM, no AAC/Opus in the path (per this project's capture);
- a 44.1 kHz JACK/ALSA sink while the source rate still needs live capture;
- a resampler that is linear 16-bit interpolation, not transparent;
- no working volume binding through AudioProcess/HMI A4A focus;
- the `vmostFblockRegister`/vMOST source-registration path is not wired for
  this use, and AudioProcess-DSI IDs are candidates, not live-validated;
- no focus helper has been built, and the direct Evo bridge remains a
  physical diagnostic.

Consequently, audio is not a small tuning issue. It is the main unresolved
integration task for this route. Sessions also need a more reliable lifecycle
and less latency before this is more than a video demonstration.

### The open-source `carplay-en1` route

The same repository contains
[`carplay-en1/`](https://github.com/lerngaertenforchheim/ENTRY_NAV1-CARPLAY/tree/main/carplay-en1)
— an EntryNav1 hardware layer for the upstream GPL `entry-carplay` core:

- `en1_display.c` starts GStreamer 0.10's
  `fdsrc ! nv_omx_h264dec ! nv_gl_eglimagesink` on X11;
- `en1_touch.c` maps evdev touch events;
- `cp_knob_evo.c` is the upstream controller code with the EN1 vMOST socket;
- ALSA and vMOST audio-source modules are still the EntryNav2 versions.

This is important because it is the first public, concrete EN1 HAL for the
GPL core. However, its own README says it is **not** the chain that produced
the reported video. It builds and passes host tests, and the replacement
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

`SirNumb/entrynav1-android-auto` appeared on 2026-12-31. Its main branch has
only two commits, the last adding the Unlicense. It publishes a tag
`v0.1.0-alpha` with three binary assets. The code is a native C client built
around `micro_aap`, nanopb, mbedTLS and OpenH264, plus a `--hw` variant with
an NVIDIA OMX backend. The README claims a great deal: AOA 2 USB, TCP and
virtio-serial transports, async GLES rendering, 48 kHz PCM mixing/ducking,
vMOST controller input, a DLT-based menu watcher, a QEMU/IDEmu setup with
host GLES forwarding and simulated vMOST.

The project is valuable as a design and as a bundle of code for a first
head-unit experiment. Its QEMU work is real enough to be a serious testbed;
the existing HMI+QEMU work from the broader discussion shows why this can look
close to a car. But that is not the same as a physical result.

### Why it is not yet a validated Android Auto solution

There are several independent reasons to keep it in the prototype column:

1. **No physical-car or real-phone result is published.** The repository
   describes how to run it on a real unit, but the tests and measurements are
   from the PC/QEMU/IDEmu environment. The Android Auto developer server over
   ADB and `virtio-serial` is specifically an emulator route.
2. **The open fix PR is not merged.** PR #2 by `cars-done` (2026-12-31
   21:35 UTC) states that everything was tested on a PC only, nothing ran on
   a head unit or a real phone, and the current tree has defects including:
   - Zig's target flags still allowed NEON code, which would raise `SIGILL`
     on the NEON-less Tegra 2;
   - `USBDEVFS_BULK` can lose/repeat data on time-limited bulk transfers;
     the PR replaces it with usbfs URBs and stops asking unrelated devices
     (hubs, storage, headsets, iPhones) to switch to accessory mode;
   - the default audio path enabled no ALSA device unless `EN1_ALSA_DEV` was
     set, and the mixer ran in a way that could stall video/input;
     - picture hiding could block on a slow decoder;
   - the OMX wrapper could free buffers too early, had a 32-buffer limit and
     cut packets;
   - TLS could loop when its output buffer filled; the main loop did not
     reliably end on phone goodbye;
   - fast knob turns lost steps; the menu watcher did not restore its own
     launched process/options.
   The PR also adds tests for these areas. Until merged and independently
   checked, the existing `v0.1.0-alpha` assets precede these fixes.
3. **The build is not self-contained.** `aa/build_aa.py` expects external
   sources under `aa/` (`micro_aap`, mbedTLS, nanopb, OpenH264) and has
   hard-coded Windows paths. Those sources are not in the checkout. The PR
   addresses path discovery and adds tests, but the current main cannot be
   rebuilt solely from the repository as cloned.
4. **The README mixes current and planned state.** It lists the hardware
   `libnvomx` backend and “measured live RAM” in the highlights, while the
   performance section still calls adding that decoder backend a planned next
   step. It does not clearly separate the PC/IDEmu measurements from the
   proposed Tegra 2 numbers. The numbers are useful as targets, not as proof.
5. **No camera arbitration.** The PR itself calls out that `en1_aa` does not
   notice the reverse camera on its own; it needs another process to send
   `car on`, and whether BMW's camera picture lies above the proposed ILM
   surface is unknown. That alone blocks any road-use claim.
6. **The described platform hooks are not all established.** The project's
   maintainer correctly notes in issue #1 that stock EntryNav1 has no
   `sd-bus`, no `bluetoothd`/`org.bluez` service and a Harman WiCoME
   Bluetooth stack. The proposed ALSA `dev_a4a`/`TDM` bypass still has to be
   proven on the real vMOST/audio routing, the same gap as CarPlay.

The most defensible description is therefore: **an ambitious, Unlicense
Android Auto client and QEMU+IDEmu bring-up kit whose first real-head-unit
test is still ahead of it**. It should be treated as a candidate test build
after PR review, not as a working install.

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
3. The H.264 High Profile problem is confirmed on the physical unit: the
   stock TVMR path did not decode that iPhone stream, and a software FFmpeg
   helper is being used. The cost is latency and artifacts; the frame drops,
   helpers and decoder restarts are now explicitly studied offline.
4. The common blocker is audio: the native daemon's vMOST `FBlock`-register
   path leaves no sound, and focus/volume via AudioProcess/HMI A4A is not
   live. Audio was not solved by the CarPlay work and is unproven in the AA
   work.
5. Android Auto acquired a new, code-rich native repository and an
   IDEmu/QEMU showpiece, but not a car result. Its open PR is a necessary
   review gate.
6. Offline HMI simulation reached the original `HmiMain3D` in a separate
   `130.016.001` QEMU environment, albeit without published emulator code or
   CarPlay.

## Recommended path

1. **Treat the CarPlay GPL chain as the engineering base, not the native
   third-party daemon as the product.** The primary CarPlay project's
   `carplay-en1/` HAL plus upstream `entry-carplay` is the route we can
   inspect, build, fix and publish. The third-party native daemon is a
   useful behavioural reference and is the only one with reported video, but
   its excluded bundle makes the chain non-reproducible from the public
   repository.
2. **Use the physical-car report as a feasibility proof and a warning list.**
   It proves the wired iPhone path can reach a real HMI. It does not prove
   audio, stability, persistence or safety. Reproduce the display path on
   our own unit only after the display-clip gate; do not install the native
   daemon over the HMI on a primary car.
3. **Do not use `SirNumb/entrynav1-android-auto` main or its prebuilt
   `v0.1.0-alpha` on a head unit yet.** Review and test PR #2 on a PC/QEMU
   first; merge the NEON and USB fixes, rebuild, then plan a bench test with
   the real phone. Even then, audio routing and camera yield remain
   unproven.
4. **Do not invest in the NBT/EntryNav2 projects as port bases.** They remain
   valuable for protocol, HMI, audio and safety patterns. The direct code
   foundations are `entry-carplay` + `entrynav1-carplay`/`carplay-en1` and the
   permissive CCPA protocol. Do not copy PolyForm NC code into a GPL or
   Unlicense project.
5. **Set the next gate around the missing shared hardware facts**, not more
   application code:
   - display clip visible on the real HMI, with clean hand-back;
   - real audio out through the unit's ALSA/vMOST source path;
   - audio focus/volume and microphone;
   - reverse-camera/PDC/warning priority;
   - cold boot/service persistence and uninstall.
6. **Keep the two primary CarPlay copies aligned.** Community review is on
   `entrynav-dev` while the newer code is in `lerngaertenforchheim`; a fix
   merged only in one will otherwise be lost. Port the evdev touch fix to the
   current head, and ask the maintainer which repository is canonical.

## Evidence source index

| Source | What was read |
|---|---|
| `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` | README, `docs/TEST-STATUS.md`, `docs/ARCHITECTURE.md`, `docs/SOFTWARE-DECODER.md`, `carplay-en1/README.md`, `NOTICE.md`, full history |
| `entrynav-dev/ENTRY_NAV1-CARPLAY` | README, history, issues #1/#3 and PR #2 |
| `SirNumb/entrynav1-android-auto` | README, source tree, `aa/build_aa.py`, `LICENSE`, tag/release, PR #2 body and README branch, issue #1 discussion |
| `Tsherkin/bmw-entrynav-android-auto` | README, `docs/progress.md`, issue #2 |
| `mathisverleye02-arch/MINI-EntryNav1-CarPlay` | README and published scope/results |
| `alpgucuk/entrynav1-surface-adapter` | README and open issues/PR overview |
| `brobaini/entrynav1-carplay-lab` | README and scope |
| `mahmoodali-01/entrynav1-carplay` | README, issue #2 discussion including the QEMU HMI report, branch list |
| `SimonRenggli1/entrynav1-carplay` | README, `RESEARCH.md`, `ROADMAP.md`, HAL mock; local host/ARM mock build on 2026-12-30 |

No head unit, phone or vehicle was contacted for this review. No firmware,
credentials or private evidence was copied into this repository.
