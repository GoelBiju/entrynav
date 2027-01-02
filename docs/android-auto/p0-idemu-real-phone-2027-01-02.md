# Android Auto P0: real-phone capture in IDEmu

**Date:** 2027-01-02

**Scope:** one real Android phone against the public IDEmu EntryNav1
environment, using the current `en1_aa` software build. This is not a
physical head-unit, USB AOA, T20 decoder, audio, display or car-safety test.
No raw Android Auto frames, map imagery, device identifiers or screenshots
are published here.

## Setup

- IDEmu: `SirNumb/IDEmu` main `05ea53b`, with the official macOS v0.3.0
  `glhost7`/`qemu-system-arm` binaries.
- Firmware: authorized 130.026.001 PSdZData SWFLs `00002465`, `00002466`,
  `0000225e` and `0000225f`.
- Client: `SirNumb/entrynav1-android-auto` `v0.1.1-alpha` software build
  (`en1_aa`, SHA-256
  `bbeb70692483f6afa11aace10cab361f942d0a07b47cc56f0b5ff0fa4d9a0a6f`).
- Phone: Samsung SM-S928B, Android 17, Android Auto
  `18.2.664664-release`.
- Transport: wireless ADB to the Mac, Android Auto developer head-unit
  server, IDEmu's TCP bridge to guest `/dev/vport0p6`. This is not a USB AOA
  test.
- Video capture: guest environment `EN1_AA_DUMP_H264=/tmp/aa.h264`, then
  `en1_aa --dev "$EN1_AA_DEV"`.

## Observed result

- The current client completed Android Auto version negotiation, opened
  video/input/microphone/Bluetooth/audio channels, and started the video
  session.
- The stock HMI was replaced by the Android Auto Waze/music interface at
  800×480. It was visible in IDEmu. The client log reported
  `[AA-VID] decoded frame #1 (800x480, stride=864/432)`.
- On stop, the stock HMI menu returned to the IDEmu display.
- The H.264 dump is 1,047,601 bytes:
  - 1,478 NAL units;
  - 1,476 picture starts;
  - 1 IDR/I picture, 1,475 P slices, 0 B slices;
  - SPS and PPS at the start of the stream.
- The analyzer and an independent `ffprobe` agree:

```text
Profile: Baseline
profile_idc: 66
constraint flags: 0x80
Level: 3.1 (level_idc 31)
Resolution: 800x480
Chroma: 4:2:0, 8-bit
Entropy coding: CAVLC
transform_8x8_mode_flag: 0
B frames: none observed
max_num_ref_frames: 1
```

SPS NAL (hex): `6742801fda0320f69a8080808368509a80`  
PPS NAL (hex): `68ce06f2`

Using the T20 measurements from the CarPlay work, these syntax parameters
are inside the hardware-decoder envelope: Baseline, CAVLC, no 8×8. The
hardware decoder still has to be tested on the physical unit for real buffer,
pixel and display behavior.

## Additional finding: graceful goodbye

The shutdown log contained:

```text
[AA] sending graceful ByeByeRequest
[en1_aa] stopping: NALs=1477 bytes=1047601
```

The README's "No goodbye to the phone" limitation is therefore stale for this
release. This proves only that the client emits the request in IDEmu;
physical USB shutdown and phone-side reconnect still need a car test.

## IDEmu build note

The current builder failed on `ubi-reader` 0.8.12 because it imports
`ubireader.ubifs.output.process_reg_file`, while the installed package
exports `_process_reg_file`. A local compatibility fallback allowed image
assembly to complete. This should be submitted upstream to IDEmu.

## Evidence boundary

This run confirms the codec/profile negotiated by this phone and AA version,
and that the current client can receive, decode and render that stream in an
emulated EntryNav1 HMI. It does not validate:

- physical USB AOA 2.0 on the head unit;
- the T20 NVOMX decoder, buffers or pixel correctness;
- ALSA/vMOST audio, volume or microphone;
- the real LayerManager/video plane or HMI focus;
- camera, PDC, warning priority, recovery or road safety.
