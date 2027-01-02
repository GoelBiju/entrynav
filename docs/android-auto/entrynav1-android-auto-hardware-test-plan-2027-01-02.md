# EntryNav1 direct Android Auto: first physical test plan

**Status:** prepared 2027-01-02; deferred until the car is available. No
physical EntryNav1, phone or vehicle was contacted while preparing this.

**Route:** no purchased hardware. Use the existing Android phone, the
EntryNav1's USB host port, its 800×480 display, audio and iDrive input.
CCPA/Carlink, MMI boxes and extra screens are out of scope.

The wider, ordered test programme is in the
[car-validation matrix](entrynav1-android-auto-car-test-matrix-2027-01-02.md).
This file covers only the first decoder/transport session.

## Objective

The first car session should answer one narrow question:

> Can the target EntryNav1's NVIDIA T20-family hardware H.264 decoder decode
> a real Android Auto stream, and if not, what exactly did the phone send?

This is deliberately **not** the first full Android Auto test. Audio routing,
visible display integration, camera priority, long-session stability and
installation are later gates. The first session collects evidence even if the
display remains black.

## Why the decoder question is unresolved

The direct Android Auto client has two binaries:

| Binary | Decoder | Release-size trade-off |
|---|---|---|
| `en1_aa_hw` | `dlopen("libnvomx.so")` → `OMX.Nvidia.h264.decode` | ~344 KB; intended for the real EntryNav1 NVIDIA decoder |
| `en1_aa` | OpenH264 software decoder | ~679 KB; the path used in the PC/IDEmu tests |

The public `v0.1.1-alpha` release assets were inspected locally:

- `en1_aa_hw`: 32-bit ARM hard-float ELF, SHA-256
  `b963616efc2bdfe71e963dedb8a98b06a631b869ad7460a730d112ac2df394ff`;
  contains `OMX.Nvidia.h264.decode` and the `[AA-NVOMX]` messages.
- `en1_aa`: 32-bit ARM hard-float ELF, SHA-256
  `bbeb70692483f6afa11aace10cab361f942d0a07b47cc56f0b5ff0fa4d9a0a6f`;
  contains the OpenH264/[AA-H264] messages.

These hashes identify the release used for this plan. Repackage/recheck if the
upstream assets change.

The CarPlay side already established the hardware limit on 130.026.001:

- Baseline and Main/CAVLC decode to an image.
- Main/CABAC, High/CAVLC+8×8 and High/CABAC+8×8 produced black frames.
- CarPlay sends High Profile 3.1 with CABAC and 8×8, so it requires a software
  decoder.

The target car's SoC is settled by its live boot: the kernel command line
reports `tegraid=20.1.4.0.0`, machine `p852`, and the kernel is built for the
Tegra 2 family. See the [live root audit](../live-root-audit-2027-01-01.md).
The current [EntryNav-Research issue #4](https://github.com/salihsavuran/EntryNav-Research/issues/4)
still records T20/T30 uncertainty for some other contributors' units, but that
does not apply to this target. The first test anyway relies on the decoder
behaviour actually measured here: CarPlay High/CABAC/8×8 produced black
frames. Record the device-tree/cpuinfo evidence with the result, but no
teardown or recovery-mode experiment is needed.

Android Auto may be different. Its head-unit video configuration can request
`MEDIA_CODEC_VIDEO_H264_BP` (H.264 Baseline); OpenAuto advertises that profile.
The P0 capture on 2027-01-02 already settled this for the tested phone:
inside IDEmu, the current `en1_aa` with a Samsung SM-S928B (Android 17,
Android Auto 18.2.664664-release) received **H.264 Baseline Profile 3.1,
800×480, CAVLC, no 8×8, no B frames**. That stream is inside the measured
T20 hardware envelope. The physical `en1_aa_hw` test is therefore no longer
asking whether this phone sends High; it is testing whether the real T20
decoder and buffer/GL path return correct frames for that Baseline stream.
Other phones/AA versions still need their own dump capture.

For the software fallback, the [same issue thread reports](https://github.com/salihsavuran/EntryNav-Research/issues/4#issuecomment-8250976123)
synthetic, unpaced emulated-ARM results around 42-49 fps at 800×480 for
High-profile streams with no B pictures, falling to roughly 27-34 fps at
1280×480. Those measurements are not physical EntryNav1 results, not paced
playback and not an Android Auto session. The thread also reports an OpenH264 deblocking
correction for B-skip macroblocks with 8×8 partitions; that experimental
patch is not in this kit, whose `en1_aa` release uses stock OpenH264. The
analyzer reports whether B slices are present, and pixel correctness would
need rechecking if this fallback becomes the working path.

Current evidence boundary:

- IDEmu EntryNav1 now boots the stock HMI publicly and has been exercised by
  its author with a real Samsung Galaxy Z Flip5.
- Our P0 run used a real Samsung SM-S928B in IDEmu and obtained a
  1,047,601-byte Baseline dump with 1,476 picture starts (1 IDR, 1,475 P,
  0 B), matching ffprobe. The UI was visible on the emulated HMI and returned
  to the stock menu after AA stopped. This is still emulated HMI evidence.
- That is a real-phone, emulated-HMI result. It is not a physical EntryNav1
  VDE, ALSA/vMOST or live-LayerManager result.
- No public physical-head-unit Android Auto session was found.

### Tsherkin's offline receiver: what it adds and does not

[`Tsherkin/bmw-entrynav-android-auto`](https://github.com/Tsherkin/bmw-entrynav-android-auto)
at main `66fb75e` is a useful second reference. Its latest offline CI run
passed. It tests an AASDK-based receiver against a simulated phone through
encrypted, deliberately fragmented transfers, exercises rotary/select input,
five video-focus replies (including release and reacquire), certificate
rejection, interrupted startup and a clean reconnecting session.

Its PC build and its public ARMv7/QEMU build each decode 60 generated 800×480
frames and compare every decoded I420 picture with an independent FFmpeg
decode. That pixel-level oracle and the display-focus regression matrix are
worth borrowing.

Its limits are equally important:

- the 800×480 fixture is **generated with libx264 Baseline profile**; it was
  not captured from an Android phone, so it does not establish what a real AA
  session negotiates;
- the ARM path uses the GStreamer 0.10 `ffdec_h264` **CPU** decoder, not
  NVIDIA NVOMX, and its separate "hardware" alternative is explicitly
  unvalidated;
- the public demo negotiates only video and input; audio, microphone,
  navigation and real phone authentication remain outside it;
- the repository states that no verified current-phone Android Auto session,
  stock display/audio/input integration or vehicle deployment exists.

It therefore strengthens our offline regression and pixel-comparison method
but does not change the primary `SirNumb` route, the real-phone profile
question or the need for the physical decoder test.

## The separate display problem

Do not treat "no visible Android Auto picture" as proof of hardware-decoder
failure. The client and display have independent failure modes.

`en1_aa` creates its own ILM surface (`0xAA01`) but only adds it to an
existing layer when `EN1_ILM_LAYER=<id>` is set. Without that variable it only
lists the available layers in the log. It does **not** create/splice its own
layer or change display order.

The CarPlay project's live 130.026.001 audit recorded eight stock ILM layers:

```text
0x80010000 0x80020000 0x80090000 0x80030000
0x80070000 0x80060000 0x80040000 0x80000000
```

`0x80000000` was identified as the HMI layer in that audit. Earlier display
tests also found that:

- adding a test surface to the HMI layer made the display black; removing the
  surface restored the menu;
- a separately created test layer `0x800A0000`, placed at the top, remained
  black with the surface adapter.

Therefore the first pass must **not** set `EN1_ILM_LAYER` or modify the HMI
layer. It should collect the layer list and decoder logs while leaving the
stock display untouched. Visible AA output is a separate display-integration
gate.

The issue thread adds a further warning. A [CIC maintainer reports](https://github.com/salihsavuran/EntryNav-Research/issues/4#issuecomment-8186138815)
that CarPlay video on CIC uses separate YCbCr 4:2:2 hardware surfaces rather
than the RGB HMI/ILM surface; that is first-hand for CIC, not EntryNav1. EntryNav1's
reverse engineering found a managed `CExternalPlayerController` video path,
which is consistent with, but does not prove, a similar split. Consequently
the AA client's RGBA ILM surface might not be the final video seam even if a
layer ID is found. Display integration is therefore explicitly outside this
first decoder test.

## Before the car: offline preparation

The following is complete or can be done without the car:

- [x] Inspect the public release binaries and record decoder markers/hashes.
- [x] Add the offline H.264 dump analyzer:
  [`tools/analyze_aa_h264_dump.py`](../../tools/analyze_aa_h264_dump.py).
- [x] Add and run its tests:
  [`tests/test_analyze_aa_h264_dump.py`](../../tests/test_analyze_aa_h264_dump.py).
- [x] Check the parser against FFmpeg-generated Baseline, Main/CAVLC,
  Main/CABAC, High/CABAC/8×8, multi-slice and B-slice streams, plus a public
  real 800×480 Main/CABAC/30 fps sample. The parsed profile, dimensions,
  entropy mode and 8×8 flag agreed with `ffprobe`/the stream parameters.
- [ ] Copy the release binaries and the read-only `aa/en1_probe.sh` source
  script into a transfer folder; do not install anything.
- [ ] If a phone is available before the car session, repeat the capture in
  IDEmu to confirm the phone's AA stream and analyzer workflow. This is useful
  but not a substitute for the physical test.
- [ ] On the test day, record phone model, Android version, Android Auto
  version, USB cable and whether the phone's developer Headunit Server was
  off. The car test is direct USB AOA and does not use the developer server.

The analyzer parses SPS/PPS and reports:

- profile (`Baseline`/`Constrained Baseline`, `Main`, `High`, …);
- profile_idc, constraint flags and level;
- resolution, chroma format, bit depth, reference count and SPS fps when VUI
  timing is present;
- entropy coding (CAVLC/CABAC);
- `transform_8x8_mode_flag`;
- audit picture starts, IDR starts, NAL counts and slice types;
- whether the stream is inside the measured EntryNav1 decoder envelope:
  **Baseline or Main + CAVLC + no 8×8**.

It does not call `ffprobe` or access a network. Use `ffprobe` independently as
a second opinion:

```sh
python3 tools/analyze_aa_h264_dump.py aa-hw.h264 --json > aa-hw.profile.json
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,profile,level,width,height,pix_fmt,has_b_frames \
  -of json aa-hw.h264 > aa-hw.ffprobe.json
```

The analyzer reports `unknown` when the parameter sets are absent, use
unsupported slice groups, or contain a parse ambiguity. Do not convert an
`unknown` result into a pass.

## Preconditions on the unit

- The last recorded vehicle state (2027-01-02) is field mode with OBD SSH and
  DLT closed, the original 96 udev rule restored and the KISU USB hook
  removed. Regain debug root deliberately before this test and plan the
  return to field mode; do not treat the AA staging files as a root route.
- Known working root SSH state for the target car, or a bench unit.
- The target software branch is the tested 130.026.001 environment.
- Stock HMI, `ceconn`, `vmostd` and the display are working before starting.
- Phone charged; Android Auto functional; USB data cable; no hub.
- Head-unit volume low or muted. Audio is not being judged.
- Vehicle stationary. This is a bench/stationary experiment, not a road test.
- No boot service, `/etc` edit, firewall change, HMI plugin install or flash.
  Stage only in `/tmp/aa-test/` and remove it afterwards.

## Test sequence

### Step 1 — record the starting state

On the unit, record read-only facts in the capture directory:

```sh
mkdir -p /tmp/aa-test
date -u > /tmp/aa-test/start.txt
uname -a >> /tmp/aa-test/start.txt
cat /proc/version >> /tmp/aa-test/start.txt 2>&1
cat /proc/cpuinfo >> /tmp/aa-test/start.txt 2>&1
for p in /proc/device-tree/compatible /proc/device-tree/model \
         /sys/firmware/devicetree/base/compatible; do
  [ -r "$p" ] && { printf '%s\n' "$p"; cat "$p"; echo; }
done >> /tmp/aa-test/start.txt 2>&1
pidof HmiMain3D >> /tmp/aa-test/start.txt 2>&1
pidof ceconn >> /tmp/aa-test/start.txt 2>&1
pidof vmostd >> /tmp/aa-test/start.txt 2>&1
```

Copy `en1_probe.sh`, `en1_aa_hw` and `en1_aa` into `/tmp/aa-test/`, verify
their hashes/executability, then run the read-only probe and save its output:

```sh
cd /tmp/aa-test
chmod 755 en1_probe.sh en1_aa_hw en1_aa
sh en1_probe.sh > probe.txt 2>&1
```

If the probe reports a missing runtime dependency or an unexpected ABI, stop
and collect the probe output before running the client.

### Step 2 — hardware-decoder run

Start `en1_aa_hw` in the background with the video dump enabled. Leave
`EN1_ILM_LAYER` unset. `--seconds` guarantees the client stops even if the
phone never connects or the operator loses the SSH session.

```sh
cd /tmp/aa-test
EN1_AA_DUMP_H264=/tmp/aa-test/aa-hw.h264 \
  ./en1_aa_hw --usb --seconds 120 \
  --daemon /tmp/aa-test/hw.pid /tmp/aa-test/hw.log
```

The daemon command returns immediately and writes the child PID to `hw.pid`.
Optionally record CPU samples while it is alive:

```sh
pid=$(cat /tmp/aa-test/hw.pid)
while kill -0 "$pid" 2>/dev/null; do
  printf '%s ' "$(date +%s)" >> /tmp/aa-test/hw.cpu
  awk '{print $14 + $15}' "/proc/$pid/stat" >> /tmp/aa-test/hw.cpu 2>/dev/null \
    || break
  sleep 5
done
```

This samples `utime + stime` jiffies. Record `getconf CLK_TCK` too if
available; it is normally 100. CPU load is supporting evidence, not the
primary decoder gate.

On the phone, unlock it and keep Android Auto in the foreground. Do not start
the developer Headunit Server. The phone may first show an Android Auto
permission/prompt; accept the normal wired connection. Do not unplug for the
whole capture.

Wait for the client to exit. Then inspect and copy:

```sh
cat /tmp/aa-test/hw.log
ls -l /tmp/aa-test/aa-hw.h264
cat /tmp/aa-test/start.txt
pidof HmiMain3D
```

### Step 3 — software fallback run

Unplug the phone, wait for the phone to leave accessory mode, then repeat with
the software-decoder binary. Use a new dump and log:

```sh
cd /tmp/aa-test
EN1_AA_DUMP_H264=/tmp/aa-test/aa-sw.h264 \
  ./en1_aa --usb --seconds 120 \
  --daemon /tmp/aa-test/sw.pid /tmp/aa-test/sw.log
```

Capture CPU with the same loop using `sw.pid` and `sw.cpu`.

Do not run both binaries simultaneously. Each opens the USB AOA device and
creates ILM surfaces; concurrent runs would make the evidence ambiguous.

### Step 4 — cleanup and preserve evidence

After both processes have exited:

- unplug the phone;
- confirm the stock HMI is responsive and the display is not black;
- confirm no `en1_aa`/`en1_aa_hw` process remains;
- copy the logs, parameter-set results, dumps and CPU samples off the unit;
- remove `/tmp/aa-test/` only after a second copy is verified.

If the HMI is left black after the process exits, do not start other
experiments or reboot blindly. Record the process/ILM state and recover the
known stock display state first.

## Evidence that the decoder initialized and returned a frame

Look for both of these in the hardware run:

```text
[AA-NVOMX] Tegra 2 VDE OMX.Nvidia.h264.decode ready ...
[AA-VID] decoded frame #1 (...x..., stride=.../...)
```

The first line means `libnvomx.so`, the OMX component and the EntryNav1 VDE
(T20 family) initialized. The second means the decoder returned a YUV frame
to the GL renderer. The dump plus `[AA-VID] layers:` identifies the stream
and the available display layers. A black display layer does not erase either
result.

**Returned frames are not yet proof of correct pixels.** A hardware decoder
can return buffers containing black or garbage pictures; the CarPlay High
profile failure was exactly such a black-picture case. Tsherkin's offline
receiver checks every decoded YUV frame against FFmpeg. The current AA release
does not expose decoded YUV output, and the first pass has no assigned display
layer. This test can therefore qualify the hardware path as a **candidate
that initialized and returned frames**, but pixel correctness still requires
a visible picture or an added decoded-frame capture.

For the software run, the corresponding marker is from OpenH264 and the same
`[AA-VID] decoded frame #1` line. The absence of `[AA-NVOMX]` messages is
expected there.

## Go/no-go matrix

| Observation | Conclusion | Next action |
|---|---|---|
| Dump parses as Baseline/Main-CAVLC, no 8×8; hardware logs `ready` and `decoded frame #1` | **Hardware decode candidate initialized and returned frames.** This is the preferred path but pixel correctness is still unverified | Add a decoded-frame/reference comparison or visible output; then test longer-session performance |
| Dump is High or CABAC/8×8 | Phone did not negotiate Baseline; the hardware result is expected to fail | Use `en1_aa` for the session and investigate where `micro_aap` sets the codec/display configuration; do not call it a hardware failure |
| Dump is Baseline but `[AA-NVOMX]` fails at init/configure/decode | Real hardware-driver/buffer/GL problem | Keep both logs and the dump; diagnose NVOMX separately |
| Phone never enters AOA or no stream arrives | USB/AOA or session gate, not decoder | Capture USB enumeration, `dmesg`, the phone prompt and process log |
| `decoded frame #1` appears but screen stays on HMI | Expected while no display layer is assigned | Treat display integration as a separate gate; do not add surfaces to the HMI layer |
| `decoded frame #1` appears but no decoded-pixel oracle exists yet | Returned buffers, not proven correct pictures | Compare decoded I420 against FFmpeg/OpenH264 as Tsherkin's tests do, or validate a visible AA picture |
| Screen goes black and HMI does not return after process exit | Display ownership/cleanup problem | Stop the test and recover stock display state; do not proceed to audio/camera tests |
| Software run also produces no decoded frame | Session, input or platform dependency problem | Compare both logs before drawing a decoder conclusion |

## After the decoder gate

Only after the physical decoder result is understood:

1. **Display:** determine how the AA surface can be shown without taking over
   the HMI layer. The car needs stock menus, RVC/PDC/warning priority and a
   clean return. The CarPlay HMI-plugin result is a useful reference, but it
   is not the same ILM path. Investigate whether EntryNav1 needs a dedicated
   YCbCr video plane (as the CIC maintainer describes for CIC) rather than
   only an RGBA surface on the HMI/ILM layer.
2. **Audio:** use the CarPlay project's AuxIn 24.0C/F4/CM/JACK findings once
   that helper source is published or reimplemented. The current AA raw-ALSA
   fallback is not proof of speaker routing or working volume.
3. **Input:** test the existing E5/vmost path on the real unit and verify that
   the controller does not simultaneously move the stock iDrive menu behind
   the picture.
4. **Performance:** measure real input-to-picture latency and CPU load before
   calling 30 fps usable. A software-only result needs comparison with the
   CarPlay 15-20 fps limit and with the issue thread's unpaced synthetic
   OpenH264 numbers; those synthetic numbers are not a physical-unit result.
5. **Safety:** camera/PDC/warning priority, driver exit, ignition cycles and
   long-session recovery. None is established by this test.

## Test record

Fill this in on the day; leave blank until measured:

| Field | Hardware run | Software run |
|---|---|---|
| Date/time (UTC) | | |
| Unit / software / display | | |
| SoC identity evidence (cpuinfo/device tree) | | |
| Phone / Android / Android Auto version | | |
| USB cable / hub | | |
| Process version and SHA-256 | | |
| `en1_probe.sh` result | | |
| AOA connected? / time to first frame | | |
| `[AA-NVOMX]` ready / OpenH264 init | | |
| Decoded frame #1 dimensions | | |
| SPS profile / level / constraints | | |
| SPS resolution / fps | | |
| CAVLC or CABAC | | |
| `transform_8x8_mode_flag` | | |
| Picture starts / IDR starts in dump | | |
| CPU samples / observed smoothness | | |
| Visible AA picture? | | |
| Decoded-pixel comparison or visible-output validation | | |
| Stock HMI after exit? | | |
| Notes / anomalies | | |
