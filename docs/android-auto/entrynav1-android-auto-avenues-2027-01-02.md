# EntryNav1 Android Auto and emulator avenues

**Date:** 2027-01-02

**Question:** with an Android phone as the priority, is the CarPlay-first
approach the best development route? What do the EntryNav1 QEMU projects and
other GitHub efforts change?

**No-new-hardware constraint (added later on 2027-01-02):** the owner does
not want to buy an adapter, an MMI box or another screen. The CCPA/Carlink
dongle route is therefore **excluded from the recommended plan**, not merely
deprioritised. The primary route uses only the existing Android phone, the
head unit's USB host port, display, audio and input. CCPA remains a protocol
and software reference.

**P0 update (2027-01-02):** the current `en1_aa` client and a real Samsung
SM-S928B in IDEmu negotiated **H.264 Baseline Profile 3.1, 800×480, CAVLC,
no 8×8, no B frames**, inside the measured T20 decoder envelope. The map and
music UI was visible in the emulated HMI and returned to the stock menu on
stop. The profile question is resolved for this phone/Android Auto version;
physical USB/NVOMX/audio/display validation is still pending.

## Verdict

**No — for an Android Auto owner, the CarPlay project should not be the lead
development path.** It is the most advanced *platform integration* work and a
valuable source of shared EntryNav1 fixes, but its phone stack and HMI path
are Apple-specific. The best primary Android Auto route is:

> **Direct native Android Auto over the head unit's USB host port using
> `SirNumb/entrynav1-android-auto`, then reuse the CarPlay project's proven
> EntryNav1 audio-routing, input, HMI and lifecycle findings as the shared
> platform layer.**

CCPA/Carlink is no longer a fallback under this constraint: it requires a
purchased dongle and still needs an EntryNav1 host receiver. It is also more
platform work than the direct Android Auto client, which already contains the
phone-side protocol stack, USB AOA, TLS, video decode and GL renderer. Its gap
is hardware validation, not a missing protocol.

QEMU is valuable as a development harness. It is not a substitute for the
head-unit gate. The earlier statement that no public original-HMI EntryNav1
emulator existed is now superseded: `SirNumb/IDEmu` has a public EntryNav1
fork that boots the stock `HmiMain3D` in QEMU from user-supplied firmware, and
the author reports and we reproduced a real Android phone session against it.
That is still an isolated emulator, not physical USB/display/audio hardware.

## Evidence map

### Android Auto

| Repository | Status | Relevance to an EN1 Android Auto build |
|---|---|---|
| [SirNumb/entrynav1-android-auto](https://github.com/SirNumb/entrynav1-android-auto) | Main `d8a035f`; `v0.1.1-alpha`; PR #2 merged; **no physical-unit proof**. Author reports a real-phone session in IDEmu | **Primary.** Native C client using `micro_aap`, mbedTLS, OpenH264/NVOMX, USB AOA, ALSA, EGL/GLES and GENIVI ILM; has host tests and hardware/software decoder variants. Arm code is NEON-free and hardened. Source depends on external `micro_aap`, so a linked binary is GPL-3.0 despite the repo's Unlicense. |
| [entrynav-dev/entrynav1-android-auto](https://github.com/entrynav-dev/entrynav1-android-auto) | Same main `d8a035f`; a mirror, not a second implementation | No additional work. Use the upstream project. |
| [Tsherkin/bmw-entrynav-android-auto](https://github.com/Tsherkin/bmw-entrynav-android-auto) | Offline AASDK receiver; generated 800×480 **Baseline** fixture; PC and ARM QEMU decode 60 frames with GStreamer 0.10 CPU; CI passes; no real phone or car | Best reference for disciplined offline test/pixel/focus gates and fragmented encrypted transfers. Its Baseline fixture is generated, not a real phone negotiation, and its ARM test does not use NVOMX. Not a deployable client. |
| [Jiraiya43/EntryNav2-Android-Auto](https://github.com/Jiraiya43/EntryNav2-Android-Auto) | Mature EntryNav2 project (v1.2.0, active community, hardware results); explicitly not for EntryNav1 | Useful source of architecture, UX, audio-route and safety patterns. Its kernel, USB, HMI, audio and kernel dependencies do not run on EN1. |
| [CallMeLewis/AA-EntryNav](https://github.com/CallMeLewis/AA-EntryNav) | EntryNav2 wireless Android Auto | Same generation boundary: reference, not target code. |

### CarPlay

| Repository | Status | Relevance to an EN1 Android Auto build |
|---|---|---|
| [entrynav-dev/entrynav1-carplay](https://github.com/entrynav-dev/entrynav1-carplay) | Main `d6b19a0`. Best live run (2027-01-02): audio, volume, moving video and input together at 15 fps on one F31. Working helper sources and big-endian bridge are not published yet. | **Primary source for shared platform knowledge.** Its AuxIn/F4/CM audio route, E5 input bridge, HMI/plugin experience and safety discoveries are highly relevant to AA. Its Apple/iAP2 stack is not. |
| [entrynav-dev/entrynav-tools](https://github.com/entrynav-dev/entrynav-tools) | HMI plugin, live-tested on a real EN1 130.026.001; read-only Settings page | **New and relevant for AA UX.** Proves a custom HMI plugin can load, add a page and run on the actual unit. It does not render video or launch an app. It is a template, not an Android Auto launcher. |
| [SimonRenggli1/entrynav1-carplay](https://github.com/SimonRenggli1/entrynav1-carplay), [alpgucuk/entrynav1-surface-adapter](https://github.com/alpgucuk/entrynav1-surface-adapter), [mahmoodali-01/entrynav1-carplay](https://github.com/mahmoodali-01/entrynav1-carplay), [brobaini/entrynav1-carplay-lab](https://github.com/brobaini/entrynav1-carplay-lab) | Offline/mock/display-adapter work, no EN1 hardware run | General graphics, test and interface references; not an AA implementation. |

### Emulators and HMI tools

| Project | What actually runs | What it does not establish |
|---|---|---|
| [salihsavuran/EntryNavLab](https://github.com/salihsavuran/EntryNavLab) | Synthetic ARM Linux guest in QEMU, replay telemetry, host-rendered panels, signed tooling; original iDrive has **not** booted | Does not validate BMW HMI, LayerManager integration, USB phone behaviour or audio. Useful for component tests, not acceptance. |
| [SirNumb/IDEmu](https://github.com/SirNumb/IDEmu) EntryNav1 fork | Public EntryNav1 builder, stock `HmiMain3D` in an isolated QEMU guest, host GLES forwarding, ILM/vMOST/input shims; author reports a real Galaxy Z Flip5 session with Coolwalk Waze/Spotify, 420-456 H.264 NALs per short run and working focus-ring input | Still an isolated guest using user-supplied firmware, not a physical USB/ALSA/vMOST or display-timing test. The upstream IDEmu licence is PolyForm Noncommercial; the AA repo's own EntryNav1 shims are Unlicense. |
| Tegra2 QEMU report in `mahmoodali-01/entrynav1-carplay` issue #2 (2026-12-27) | First-hand report of original `HmiMain3D`, libraries, Lua/assets, offscreen Xorg, LayerManager and dummy vMOST running in a patched Tegra2 QEMU setup. Uses 130.016.001 firmware and modified HMI/dev-menu sources. | Code, image recipe and display adapter are not published; not 130.026.001, no CarPlay or AA session, no real audio, no physical bus. Needs independent reproduction. |
| [frozturk/EntryNav2-Emulator](https://github.com/frozturk/EntryNav2-Emulator), NBTFoundry, other EntryNav2 emulators | Other generations (EntryNav2/NBT) | Do not transfer HMI/ABI findings to EntryNav1. The names are similar; the hardware and software stacks are not. |
| Generic `digetx/tegra2_qemu` / `tegra20-qemu` work | Base Tegra2 machine model, kernel/device-tree experiments | A foundation for original-HMI emulation, not an EntryNav1 product or a running EN1 HMI. |

**QEMU conclusion:** the public IDEmu EntryNav1 fork is now the most useful
AA development environment: it runs the stock HMI, exposes display/input
shims and is the environment behind the author's real-phone session. It still
cannot replace the physical unit for the USB AOA, NVOMX, ALSA/vMOST, timing,
camera or cold-boot acceptance tests. The separate unreleased `cemck` Tegra2
setup remains a useful comparison, but it is no longer the only original-HMI
report.

## Why the CarPlay-first route is not the best AA strategy

The latest CarPlay run solves EntryNav1 problems that matter to both:

- A4A source registration and audio routing via AuxIn 24.0C, CM `0x0100`,
  F4 CreateConnection/Evo and JACK;
- physical iDrive input through the E5 controller bridge and RHMI path;
- the HMI-plugin/display path on 130.026.001;
- lifecycle/cleanup and the limits of the current stock HMI integration.

But the CarPlay-specific parts do not help an Android phone:

- MFi/iAP2 authentication, CarPlay USB modes and AirPlay are Apple-only;
- the proprietary third-party CarPlay daemon/HMI plugin is not an Android
  Auto receiver;
- the H.264 High Profile/software-decoder problem is CarPlay-specific, while
  Android Auto commonly uses Baseline and the AA client targets the Tegra 2
  NVOMX decoder directly.

The useful strategy is therefore **not “build CarPlay first”** but **build a
shared EntryNav1 platform layer while keeping the phone receivers separate**:

```text
Android phone ──AOA/USB──> en1_aa ─┐
iPhone ──MFi/iAP2/AirPlay──> CarPlay ├─> shared audio (AuxIn/F4/CM/JACK)
                                      ├─> shared input (E5/vMOST/RHMI)
                                      ├─> shared display/HMI integration
                                      └─> shared supervisor/cleanup/safety
```

The CarPlay project has evidence for several shared pieces that the AA project
should adopt and test. The AA project has an already-public permissively
licensed client and test suite that can be the first hardware experiment.

## Android Auto route comparison

### A. Direct native Android Auto over USB — recommended primary

Start from `SirNumb/entrynav1-android-auto` `v0.1.1-alpha`.

Why this is the best lead:

- The phone-side stack is already present: USB AOA, TLS, Android Auto message
  handling, video decode, GL render, audio mixer, input and control socket.
- The current target is explicitly EN1/Tegra2/VFP/no-NEON/glibc2.15.
- PR #2 fixed or tested a large set of previously blocking defects and added
  real host tests under sanitizers.
- An Android phone does not need Apple's authentication chip or CarPlay
  reverse engineering.
- It avoids extra Carlink hardware if it works.

Its main risk is that **nothing has run on a physical EN1 head unit**. The
public evidence includes the author's and our real Samsung phone sessions
against IDEmu's emulated stock HMI. The QEMU/IDEmu path depends on host GLES,
virtual serial, simulated audio and simulated vMOST.

First gate order:

1. Verify AOA switching and bulk endpoints on the real USB host with an
   Android phone; Windows/Linux/Android Auto developer mode should not be the
   test basis.
2. Verify the HMI/ILM surface is visible and accepts input.
3. Verify audio through the real EntryNav1 ALSA/vMOST path. Do not assume the
   current `default`/`TDM1_O_ENT` raw-ALSA fallback selects the car speakers or
   makes the volume knob work.
4. Verify reverse camera/PDC/warnings and clean hand-back.

**H.264 profile is the key decoder question.** The target car's live boot
identifies the Tegra 2/T20 platform (`tegraid=20.1.4.0.0`, machine `p852`,
`CONFIG_ARCH_TEGRA_2x_SOC=y`; see the
[live root audit](../live-root-audit-2027-01-01.md)). Its NVIDIA hardware
decoder was measured with this project's CarPlay work: Baseline and
Main/CAVLC decode, while Main/CABAC, High/CAVLC+8x8 and High/CABAC+8x8 are
black. CarPlay's iPhone stream is High Profile 3.1 with CABAC and 8x8, so
CarPlay requires the software decoder.

Android Auto is more favourable here. Its head-unit video codec enumeration
explicitly includes `MEDIA_CODEC_VIDEO_H264_BP`, and established AA
implementations such as OpenAuto advertise H.264 Baseline. If `en1_aa`
requests H.264 Baseline and the NVOMX path accepts the real stream, it may
avoid software decoding entirely. The P0 real-phone IDEmu run confirmed that
the tested phone/version does request **Baseline 3.1, CAVLC, no 8×8, no B
frames**; it produced 1,476 picture starts in a 1,047,601-byte dump. Thus the
first car run is no longer a search for the phone's profile but a physical
validation of the T20 NVOMX/display path. The repository also contains an
OpenH264 path for other phones or if hardware decode is unusable. Do not
assume the CarPlay software-decoder requirement applies to Android Auto, and
do not assume the hardware path works until the car returns correct frames.

The full [EntryNav-Research issue #4](https://github.com/salihsavuran/EntryNav-Research/issues/4)
thread, reviewed on 2027-01-02, adds context rather than a physical AA result:
some contributors' T20/T30 identities are unresolved, while this target car's
live boot settles the T20 family; synthetic emulated-ARM OpenH264 runs report
unpaced 42-49 fps at 800×480 for High-profile, no-B-picture streams, with a
separate decoder-correctness patch for B-skip 8×8 partitions; and a CIC
maintainer reports that CIC video uses a separate YCbCr hardware plane rather
than the RGB HMI surface. The last point is CIC-first-hand and EntryNav
inference, and is another reason not to conflate the first decoder test with
display integration. None of these is a physical EntryNav1 Android Auto
session.

### B. Reuse the CarPlay platform findings for AA — recommended shared work

The CarPlay project's 2027-01-02 discovery is likely the fastest route to
real AA audio and volume:

- use the AuxIn 24.0C replacement / A4A/F4 chain for a ready A4A source;
- use CM connection `0x0100` (A4A_1_Ent_MultiMedia) as the starting point;
- send F4 messages big-endian, address `0xffff`, with the F4 shadow;
- output to `J_a4aP` so the AudioRoutingManager can connect it to the car;
- use the persistent E5 controller bridge for physical iDrive input until the
  AA input path is fully integrated.

This is not yet proven for AA. Its code is also not fully published. Still, it
targets the exact shared hardware and is more promising than guessing at
raw ALSA device names. A small shared A4A audio-route process could serve
both receivers.

The new `entrynav-tools` HMI plugin is a second reusable building block: it
proves a custom, live-tested HMI page and hook mechanism on 130.026.001. It
does not supply a video surface or process launcher, but it is a better start
for an AA menu entry than an ad-hoc DLT menu watcher alone. A future plugin
would need a way to launch the AA receiver and integrate its surface.

### C. CCPA/Carlink USB adapter receiver — excluded by the hardware rule

The CCPA is a projection bridge, not a head unit. With a suitable host it can
carry Android Auto as well as CarPlay, but on EntryNav1 it needs a purchased
CPC200-CCPA-class dongle plus a new head-unit receiver implementing the vendor
USB protocol, video decode/display, audio and input adaptation. The dongle
does not remove the host-software or vehicle-integration work.

That rules it out for this owner's no-purchase goal. I could not verify a
public EntryNav1 CCPA receiver using a custom software decoder; the only
public one found in the reviewed set remains simulation-only. If a private or
commercial host now exists, it is evidence that the approach is technically
possible, but it still requires the dongle and is not a reproducible
no-hardware solution. Also, the CarPlay High-Profile requirement does not by
itself prove that every AA/CCPA stream is High/CABAC; the actual stream must
be captured. For the direct AA route, the cleaner first test is H.264
Baseline with the existing hardware decoder.

### D. EntryNav2 Android Auto / NBT Android Auto — reference only

These projects show how a finished AA system should behave and how to handle
audio routes, input, focus, cameras and updates. Their platform code is not
transferable as-is: EntryNav2 uses different hardware, kernel, USB topology,
HMI compositor and vMOST route IDs. Use them for architecture and tests, not
as a target port base.

### E. Aftermarket MMI box — works, outside the goal

An aftermarket box would give CarPlay/Android Auto with less work, but it
does not run the receiver on the EntryNav1, uses its own display path and
does not meet the goal of a native HU-resident solution.

## Which Android Auto code base should we build on?

A fresh GitHub scan on 2027-01-02 (repositories, users, forks, branches and
issues) found **no second public direct-wired EntryNav1 Android Auto
receiver**. The relevant projects are complementary rather than equal
replacements:

| Candidate | What it provides | Decision |
|---|---|---|
| [`SirNumb/entrynav1-android-auto`](https://github.com/SirNumb/entrynav1-android-auto) | Native C AA client; real phone in IDEmu; USB AOA; both NVOMX and OpenH264 builds; ALSA mixing; vMOST input; menu watcher; host tests. Main `d8a035f`, release `v0.1.1-alpha` | **Primary implementation and upstream** |
| [`Tsherkin/bmw-entrynav-android-auto`](https://github.com/Tsherkin/bmw-entrynav-android-auto) | AASDK receiver; strict offline tests; pixel comparison with FFmpeg; display-focus release/reacquire; generated 800×480 **Baseline** fixture; GStreamer 0.10 CPU decode on ARM/QEMU | **Test and pixel oracle reference**; fallback only if SirNumb becomes unbuildable or abandoned |
| `entrynav-dev/entrynav1-android-auto`; `cars-done/entrynav1-android-auto` | Organization mirror; contributor fork with `android-auto-fixes` and `crash-reporting` branches | No independent implementation. Land changes upstream; PR #3 (fatal-signal reporting) was still open at the scan |
| [`XanderSDK33` EntryNav teardown](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering) | Hardware/HUD reverse engineering; proposed dual-BT and BT-A2DP modules in issue discussion | Useful platform/add-on work. The claimed public `android-auto/features/` tree was not present in the current public main at `a78037e`; not an AA receiver base |
| BimmerSLO issue #3 roadmap | Direct-AA and HUD coordination; no public AA implementation | Keep as coordination/reference |
| OpenAuto/AASDK in general | Mature AA protocol and head-unit projects; OpenAuto advertises H.264 Baseline | Protocol reference only. C++/Boost/Protobuf/GStreamer/FFmpeg stack is much heavier and has no EntryNav1 hardware integration |
| EntryNav2 AA / NBT AA | Mature AA behaviour on another generation | Reference only; hardware, HMI, audio and licences do not transfer as a base |
| SirNumb IDEmu EntryNav1 fork | Stock HMI in QEMU, real phone on host, GL/ILM/vMOST shims | Primary test environment, not receiver code. PolyForm Noncommercial; use as a tool, do not copy into the AA client |

### Recommendation: improve SirNumb upstream

**Yes — working on, patching and upstreaming SirNumb's implementation is the
best Android Auto route under the no-new-hardware constraint.** The reason is
what remains unsolved. The phone protocol, USB AOA transport, two decoder
paths, ALSA mixer, E5/vMOST input, menu trigger, reconnect logic and
EntryNav1 ABI are already in one small C code base. The next failures are
likely to be EN1-specific: actual USB coexistence, decoder profile/pixels,
display ownership, audio focus/volume, camera priority and cold-boot
behaviour. Those are exactly the areas where SirNumb already has code or
explicit integration points.

Switching to Tsherkin or OpenAuto/AASDK would gain protocol maturity and, in
Tsherkin's case, better test discipline, but would replace the target-specific
client with a heavier C++ stack and would not provide NVOMX, a vMOST input
path, ALSA routing or EntryNav display integration. A new receiver or an
AASDK port would add substantial work before it reached the gates SirNumb
already exposes. Tsherkin is better used to strengthen SirNumb's tests: its
decoded-pixel oracle, fragmented-transfer tests and focus-release/reacquire
cases should be ported as design patterns, not as a replacement stack.

The upstream project is active enough to justify this: PR #2 was merged,
PR #3 has an open contributor branch, and the maintainer has engaged with
module proposals. There is no formal contribution guide, so changes should
stay small, evidence-backed and modular.

### Upstream risks to settle first

- **Source reproducibility.** The repository does not contain the GPL
  `micro_aap` sources it references, and the `v0.1.1-alpha` release ships
  only the three binaries. The referenced `ref_limcet/custom_ui` path did not
  resolve publicly when checked. Testing the release and contributing tests/
  documentation is possible now, but rebuilding a modified decoder/display
  binary requires the exact third-party source revision. Ask the maintainer
  for the pinned GPL source archive or retrieval instructions before relying
  on source-level patches.
- **Keep hardware experiments separable.** Upstream the generic fixes and
  tests first; keep the display/video-plane and audio-routing work in a
  narrowly scoped branch until it has car evidence.
- **Do not mix IDEmu code into the client.** IDEmu is PolyForm Noncommercial;
  the EntryNav1 guest shims also published in the AA repo are Unlicense.
  Keep the dev environment in a separate repository.
- **If the source gap cannot be resolved**, or the upstream stops taking
  changes, then fork. Tsherkin/AASDK is the better fallback for a fully
  public dependency/build stack, but it is not the better immediate hardware
  base: it still has no phone session, NVOMX path, audio or EN1 display.

## Recommended development plan, Android Auto first

### Phase 1: one real hardware proof of `en1_aa` v0.1.1 using existing hardware

The detailed capture/runbook and evidence gates are in the
[first physical test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md).
Its first pass is a **decoder-and-stream gate**, not a full visible-AA test:
without `EN1_ILM_LAYER` the client creates a surface but does not add it to a
layer, and no correct layer for AA has been established yet. Decoder evidence
can still be collected from its log and H.264 dump.

- Use a spare/bench F31 with the known 130.026.001/800×480 target, or the
  owner's car only when recovery is settled. Preserve the stock bundle and
  keep all files in `/tmp`; do not enable a boot service.
- Run the read-only probe and confirm the expected ELF/runtime/ABI before
  loading anything.
- Test video/USB first with a single Android phone. Record the phone model,
  OS, Android Auto protocol version, USB configuration and whether AOA
  switching occurs. Capture the video SPS/PPS and whether H.264 Baseline was
  negotiated; run both the NVOMX and OpenH264 builds if necessary.
- If video works, test input, then audio through the CarPlay-discovered A4A
  route. Log LayerManager, ALSA and vMOST behavior. Do not mix camera or
  road tests into the first hardware proof.

### Phase 2: extract a shared EntryNav1 platform service

Create small shared components used by both phone receivers:

- **Audio/route:** AuxIn 24.0C replacement, CM/F4 chain, JACK outputs and
  volume/focus behavior. Start from the CarPlay implementation once its code
  is published; implement from the documented protocol if necessary.
- **Input:** persistent big-endian E5 bridge and/or per-receiver E5 handling.
- **Display/HMI:** decide between ILM surface and HMI-plugin integration;
  test both on a unit. Use the tested HMI-plugin structure from
  `entrynav-tools` for menu/launch UI and the AA repo's ILM path for video
  if it works.
- **Lifecycle/safety:** supervisor with restart limits, clean hand-back,
  camera/PDC/warning priority and logging.

### Phase 3: help CarPlay without making it the lead

- The highest-value CarPlay contribution is to get the 2027-01-02 working
  helper sources and corrected bridge published and reproducible.
- Then contribute the shared audio/input service or independent tests.
- Keep the clean GPL `carplay-en1` hardware-layer route separate from the
  third-party native daemon route; do not assume one proves the other.

### Phase 4: QEMU work as supporting CI

- Use the now-public SirNumb IDEmu EntryNav1 fork for the AA client's
  stock-HMI integration, phone-session and UI/timing work. It is the closest
  publicly available environment to the original HMI, but still an emulator.
- Use EntryNavLab for synthetic hardware-independent tests, not as proof of
  HMI/audio integration.
- Compare the public IDEmu route with the separate `cemck` 130.016.001
  original-HMI report if that setup is eventually published. Neither replaces
  the physical USB, audio or display acceptance test.

## Bottom line

For an Android phone with a no-new-hardware constraint, **direct wired native
Android Auto is the only complete candidate**: `SirNumb/entrynav1-android-auto`
v0.1.1 is an open implementation with no dongle requirement, but it still
needs a physical-unit proof. **Use it as the primary upstream rather than
starting another receiver**; borrow Tsherkin's pixel/focus tests and use the
public IDEmu environment as the pre-car testbed. CCPA/Carlink and aftermarket
boxes are excluded; the CCPA host software is reference material only. The
CarPlay project's recent work is still valuable: its A4A audio route,
HMI/input tooling and decoder findings are shared EntryNav1 platform
knowledge. Help CarPlay by pressing for publication of the missing helper
code; help Android Auto by testing H.264 Baseline/NVOMX first, then USB, HMI,
input, audio and camera on the real unit.

## Sources for the later update

- [SirNumb/IDEmu](https://github.com/SirNumb/IDEmu) and its
  [`docs/ENTRYNAV1.md`](https://github.com/SirNumb/IDEmu/blob/main/docs/ENTRYNAV1.md)
  — public EntryNav1 QEMU builder, stock-HMI startup, GL/ILM/vMOST shims and
  licences.
- [SirNumb's Jan 1 comment in BimmerSLO's roadmap thread](https://github.com/BimmerSLO/entrynav1/issues/3)
  — author report of the public IDEmu EntryNav1 work and a real Samsung
  Galaxy Z Flip5 Android Auto session; not a physical head-unit result.
- [Android Auto video/codec negotiation analysis](https://github.com/mossyhub/openautolink/blob/a70bbc0dca74ce45ae5206bc7a2f00fa2f8594d3/docs/reference/android_auto_video_negotiation.md)
  — `MEDIA_CODEC_VIDEO_H264_BP` in the head-unit display configuration.
- [OpenAuto video sink service](https://github.com/opencardev/openauto/blob/master/src/autoapp/Service/MediaSink/VideoMediaSinkService.cpp)
  — reference AA head unit advertising H.264 Baseline support.
