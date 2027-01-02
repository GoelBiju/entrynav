# Carlink on EntryNav1: build decision and staged plan

**Date:** 2026-12-30

> **Update 2027-01-01:** the primary repositories named in the newer
> [project review](entrynav1-project-review-2027-01-01.md) now contain real
> EN1 work. CarPlay has an author-reported video-only result on one F31 and a
> public `carplay-en1` HAL, while the new Android Auto project still has no
> physical-car/phone result. The architecture and gates below remain valid;
> use the review for current repository status.

> **Update 2027-01-02:** the owner narrowed the goal to no purchased hardware.
> CCPA/Carlink is therefore reference material only and is no longer a
> recommended fallback. The current Android Auto route, evidence and test plan
> are in the [Android Auto index](android-auto/README.md) and the
> [avenues analysis](android-auto/entrynav1-android-auto-avenues-2027-01-02.md).

**Status:** architecture and feasibility assessment only. No receiver has been
built for EntryNav1 and no phone/projection test was run as part of this
assessment. The SSH, EVFS and direct-wired CarPlay work behind it is described
in the [research README](../README.md) and the retained private second-car
handoff.

## Bottom line

SSH removes the installation barrier. It does not supply a display surface,
audio route, input path or a modern graphics stack.

There are two sensible builds, and they should not be confused:

1. **For wired iPhone CarPlay, do not build Carlink first.** A direct-wired
   EntryNav1 payload already exists in the retained handoff. It uses the head
   unit's own Apple authentication chip, phone USB networking and the existing
   GStreamer 0.10 display path. Its remaining unknowns are display, audio,
   input and car integration, not phone authentication. Finish its
   [gates](#path-a-direct-wired-carplay) before adding a dongle.
2. **For wired Android Auto, or one receiver for both phones, build a small
   headless CCPA receiver.** The suitable hardware is a Carlinkit
   **CPC200-CCPA** adapter. The phone connects by USB data cable to the
   adapter's own female USB port; the adapter's host-facing cable connects to
   the head unit's armrest USB port. The adapter handles the phone side. The
   EntryNav1 needs a daemon that speaks the adapter's vendor USB protocol and
   sends H.264 to the existing decoder and PCM to ALSA. This is feasible in
   principle, but the receiver does not exist yet and must pass the gates
   below.

Do **not** try to install the Android Carlink APK, the Fedora
`carlink_linux` binary, the 010.006.019 EntryNav1 CarPlay package, or its HMI
plugin on a 130.026.001 unit. Their requirements or ABI do not match.

## What "Carlink" means here

Several projects use the name:

| Component | What it is | Fit for this unit |
|---|---|---|
| [lvalen91/Carlink](https://github.com/lvalen91/Carlink) | Native Kotlin/Android app for Android Automotive OS 10+, using a CPC200-CCPA adapter | **No.** EntryNav1 is ARM Linux, not AAOS; there is no APK runtime. |
| [lvalen91/carlink_linux](https://github.com/lvalen91/carlink_linux) | Rust receiver for Linux/Fedora using a CPC200-CCPA adapter | **Not as a binary.** It needs modern GStreamer 1.0, GTK4/libadwaita, PipeWire/cpal and current libraries. Its Unlicense protocol crate and session logic are reusable references. |
| [CPC200-CCPA protocol material](https://github.com/lvalen91/CPC200-CCPA_resources) | Adapter firmware, USB protocol, capture records and host-app guide | **Useful reference.** The host-facing vendor protocol and adapter-hosted wired phone sessions are documented. It is not a ready EntryNav1 receiver. |
| [mahmoodali-01's EntryNav1 lab](https://github.com/mahmoodali-01/entrynav1-carplay) | C++ CarPlay/CCPA receiver prototype and offline tests for an F48 EntryNav1 | **Reference only.** It explicitly has no installer and no working CarPlay projection. It does flag the T20 H.264 Baseline limitation. |
| Retained direct-wired EntryNav1 payload | ARM hard-float binary using the Apple I2C authentication chip, iAP2, userspace USB networking and EntryNav1 HAL assumptions | **Closest working direction for an iPhone.** It is not installed and its display/audio/input gates are incomplete. |

The CCPA adapter is dual-role. Its host-facing cable presents a vendor USB
device to the head unit. Its single female USB-A socket is an OTG host port for
a wired phone (or storage). The adapter firmware has wired CarPlay and wired
Android Auto paths, including the phone-side USB gadget/network and Android
Open Accessory behaviour. The EntryNav1 therefore does not need to switch its
own USB port to device mode for this design. That is the main advantage over
trying to implement a direct-wired Android Auto receiver on the head unit.

The adapter does not remove the host application. It forwards H.264, PCM,
control and touch traffic; the receiver must initialize it, keep it alive,
decode and present video, route audio and return input. The dongle cannot
provide the missing EntryNav1 launch, display or audio rights by itself.

## Target constraints

These are properties of the matching 130.026.001 system, not generic
EntryNav2 assumptions:

| Area | Constraint | Consequence |
|---|---|---|
| CPU/runtime | 32-bit ARMv7 hard-float, Linux 3.1.10, glibc 2.15 | Build small ARMv7 hard-float code against the old runtime; do not expect a modern Fedora/Rust binary to run. |
| Graphics | Xorg and X11 are present; GStreamer 0.10.36, `nv_omx_h264dec` and `nv_gl_eglimagesink` are present | Use the existing decoder and X display pipeline if it works. This is not a supported third-party GUI framework. |
| Video profile | The T20/OMX path is reported as H.264 Baseline-limited; Apple CarPlay can require High Profile | Actual CarPlay and Android Auto SPS must be captured and checked. A software transcode on the T20 is not a realistic fallback. |
| Display ownership | The stock HMI renders on the same X display | A video window may be hidden, mis-stacked or interfere with the HMI. There is no proven HMI/layer plugin for this branch. A visible test clip is the first gate. |
| USB | `/dev/bus/usb` and host bulk access exist, as used by phone/Linux USB code; libusb-1.0 is not assumed installed | A small receiver can use `/dev/bus/usb` directly or bundle a userspace USB library. The CCPA's host endpoint is vendor class 0xFF with bulk IN/OUT. |
| Audio | Named ALSA PCMs such as `dev_a4a_multimedia` and `dev_mic` exist in configuration | A tone or PCM write is not proof that the car amplifier route is granted. Source ownership and microphone access require separate tests. |
| Input | Touch is expected through evdev; the iDrive controller is exposed through `/run/vmost_sockstream` | Touch and knob require separate adapters. The CCPA protocol accepts coordinates/key commands; mapping the HU's events to them is part of the build. |
| Power/access | SSH is a persistent debug state and the armrest port has limited USB power | Keep the head unit on a charger, isolate it from public networks, and verify phone charging/current draw on the adapter's host port. |

## Path A: direct wired CarPlay

The retained payload takes the iPhone directly in the armrest USB port. It
uses the HU's Apple authentication chip on `/dev/i2c-0` at address `0x10`, sets
up iAP2 and userspace NCM networking, receives CarPlay video/audio and drives
the existing display pipeline. It is the shortest route for an iPhone and
requires no Carlink hardware.

Its known gates, in order, are:

| Gate | Test | Pass condition |
|---|---|---|
| G0 | `en1_carplay --scan` | Apple device/configuration is enumerated; no missing-library startup error. |
| G1 | ACP chip read, bus 0/address `0x10`, then alternative bus/address if needed | Chip version and certificate length are returned. |
| G2 | Phone USB configuration | iPhone exposes the required configuration and network/NCM devices. |
| G3 | iAP2 pairing/authentication | Pairing and certificate exchange complete; state files appear. |
| G4 | CarPlay network/AirPlay setup | mDNS/RTSP and media setup progress. |
| G5 | Display clip, with the display **on** | The clip is visible; HMI and backlight recover after exit. |
| G6 | Audio tone and microphone | Sound reaches the speakers and the microphone path opens. |
| G7 | Touch and iDrive input | Touch and knob reach the active CarPlay session. |
| G8 | Full session and cold boot | CarPlay survives phone reconnect and a key cycle without leaving the HMI unusable. |

G5 is the immediate next test, not just a CarPlay test. The same
`gst-launch-0.10`/OMX/X path is the intended video sink for a CCPA receiver. If
G5 fails, a Carlink port would inherit that display problem.

The previous CarPlay runs used a dark display and therefore did not test
visibility. No CarPlay service was installed and no persistent change was
made by those runs. Do not install the service until the manual gates pass.

## Path B: a CCPA receiver for wired CarPlay and Android Auto

### Data path

```text
 phone (USB data + charging)
    |
    v
 CPC200-CCPA female OTG port
    |
    |  vendor USB: bulk OUT 0x02, bulk IN 0x83
    v
 EntryNav1 armrest USB host
    |
    v
 carlink-en1 receiver (proposed)
    |-- H.264 Annex-B --> /opt/media/bin/gst-launch-0.10
    |                    fdsrc ! ... ! nv_omx_h264dec ! nv_gl_eglimagesink
    |-- PCM ------------> ALSA PCM (dev_a4a_multimedia / dev_mic etc.)
    |-- touch/key events from evdev + vmost ---> CCPA control/touch messages
    `-- control socket, supervisor, logs
```

The phone is wired to the adapter, not wirelessly linked to the head unit.
The adapter is the device on the head unit's USB bus. This uses the head unit
as USB host and avoids the missing device-mode gadget path for Android Auto.

### What the receiver needs

1. **USB transport.** Find the adapter by supported VID/PID on
   `/dev/bus/usb`, claim interface 0 and perform bulk transfers on endpoints
   `0x02` (OUT) and `0x83` (IN). The upstream host guide notes that no Android
   AOA control handshake is needed on the host-facing side.
2. **Protocol and lifecycle.** Use the 16-byte little-endian framing
   (`0x55aa55aa`, length, type, inverted type), send the init sequence
   (`Open`, required `BoxSettings`/screen configuration and related messages),
   maintain the periodic heartbeat, and handle phases, connection/unplug and
   keyframe requests. `carlink_linux` has a concrete first-cut sequence; the
   CCPA host guide has the authoritative field-level detail.
3. **Video.** Strip the video sub-header, feed Annex-B H.264 to the OMX decoder
   through the same pipeline the CarPlay payload uses, request a keyframe after
   decoder loss and keep the queue shallow. This is live projection, not file
   playback; buffering old frames increases touch latency.
4. **Audio and microphone.** Use the correct PCM rate/channel format per audio
   stream, route only authorized streams and test media, navigation, call and
   microphone independently.
5. **Input.** Translate touch coordinates and head-unit keys to the adapter's
   touch/command messages. The video window and input ownership must be tied
   together so touches do not go to the HMI underneath.
6. **Lifecycle and recovery.** Start only when the adapter is present, exit
   cleanly to return the HMI and USB device, recover after phone unplug/startup
   failure, and never leave a runaway decoder or audio owner.

### Suggested implementation shape

Start with a **C99 headless daemon** rather than the GTK/GStreamer-Rust
application:

- direct `/dev/bus/usb` I/O removes a libusb build/runtime dependency;
- spawn the existing `gst-launch-0.10` process for decode/presentation, as the
  direct CarPlay payload already does, rather than link GStreamer 1.x;
- use ALSA devices or small ALSA helpers for PCM; the named EN1 PCMs are not
  the same thing as a granted vehicle audio route;
- keep the HMI menu optional. Auto-start from `systemd` on adapter/phone
  presence is the first integration; a native menu plugin is a later,
  separate project and the 010.006.019 plugin must not be loaded on this
  branch;
- build for ARMv7 hard-float against glibc 2.15 and keep the binary's
  dependencies small and inspectable.

Protocol code from `carlink_linux` is Unlicense and the CCPA reference
repository is MIT. Reuse must preserve notices, and no proprietary firmware,
credentials or vehicle data should enter the public repository.

## Open-source basis: what to fork and what to write

The open-source route is stronger than the earlier plan assumed. It does not
start with an empty receiver. There is a public EntryNav1 project whose whole
purpose is to hold the EntryNav1 hardware layer separate from the CarPlay core.

### Verified local build

[SimonRenggli1/entrynav1-carplay](https://github.com/SimonRenggli1/entrynav1-carplay)
at `65d494a` (2026-12-19) links the unmodified
[deathwalker80/entry-carplay](https://github.com/deathwalker80/entry-carplay)
core for ARM Linux against a mock of the **40 hardware functions** the core
needs. On 2026-12-30 we cloned it with its pinned upstream submodule
(`6377228`, 2026-12-18), installed Zig's cross compiler, and ran:

```sh
make deps
make test
make arm
```

The NCM/lwIP and display-panel host tests passed, as did the mock-HAL test,
and `build/arm/en1_carplay_mock` was produced as a 32-bit ARM hard-float ELF
(about 5.1 MiB). Its dynamic `NEEDED` entries are only `libm`, `libc`,
`libpthread`, `libdl` and `librt`; the highest ELF symbol version found was
`GLIBC_2.7`. `make check` could not run because this Mac lacks GNU `readelf`;
the ELF header, dynamic entries and symbol versions were inspected with LLVM
`objdump` instead.

This is a **build and host-test result, not a hardware result**. The mock
does not open a display, audio device, USB phone, Apple chip, controller or
bus. The project itself correctly said no original EntryNav1 hardware layer
has been tested. Its original blocker was not having a supported way to run
code on the unit; the EVFS/SSH workflow now supplies that on the matching
developer branches. Its pinned core also predates upstream's current 0.2.5,
so rebasing will require checking any new HAL calls upstream has added.

### What is reusable

| Source | Licence | Reusable part | Not reusable as-is |
|---|---|---|---|
| [deathwalker80/entry-carplay](https://github.com/deathwalker80/entry-carplay) | Core GPL-3.0-only; separate HMI/HUD pieces PolyForm NC | Mature wired-CarPlay stack: Linux usbfs phone access, Apple chip access, lockdown/TLS, iAP2, user-space CDC NCM with lwIP, AirPlay, H.264 framing, audio segmentation, screen geometry | The five `cp_*_evo.c` EntryNav2 modules, the iDrive HMI plugin and HUD forwarder, and EntryNav2 audio/layer-manager assumptions |
| [SimonRenggli1/entrynav1-carplay](https://github.com/SimonRenggli1/entrynav1-carplay) | GPL-3.0-only | The 40-function EntryNav1 HAL contract, the mock implementation, host tests, gated roadmap, ARM build via Zig | Hardware implementation: its mock has no real display, audio, input, USB authentication run or car behaviour |
| [valinet/nbt-aacp](https://github.com/valinet/nbt-aacp), [JayJay3071/nbt-android-auto](https://github.com/JayJay3071/nbt-android-auto) | GPL-3.0 parts (CarPlay, decoder, etc.) and PolyForm NC parts (NBT-AAD Android Auto and others); releases have their own terms | The GPL CarPlay code is the ancestor of `entry-carplay`; their mature behaviour, host tests and field reports show what a finished integration must handle | The QNX/iDrive platform code is for NBT, not this Linux ARM unit. They explicitly exclude EntryNav. The Android Auto code is not GPL-compatible and is not a drop-in for EN1 |
| [Jiraiya43/EntryNav2-Android-Auto](https://github.com/Jiraiya43/EntryNav2-Android-Auto) | PolyForm NC 1.0.0 | Complete documentation of a modern Linux ARM AA stack: protocol core, session/TLS, USB/AOA bridge, input, audio ownership and safety checks | Do not copy it into a GPL or permissive receiver. Its HMI, LayerManager, vMOST, Wi-Fi and audio modules are EntryNav2-specific |
| [lvalen91/carlink_linux](https://github.com/lvalen91/carlink_linux) and [CPC200-CCPA_resources](https://github.com/lvalen91/CPC200-CCPA_resources) | Unlicense and MIT respectively | The CCPA wire protocol, init/heartbeat sequence, video/audio parsing, input mapping and a working host-side session design; this is the permissive route for a wired CarPlay/AA dongle | GTK4, libadwaita, GStreamer 1.0, PipeWire/cpal and libusb are not present on the EN1 runtime |
| [alpgucuk/entrynav1-surface-adapter](https://github.com/alpgucuk/entrynav1-surface-adapter) | GPL-3.0-only | A host-tested RGBA-to-surface interface with trace, ILM/EGL and external-plugin backends, if the simpler GStreamer 0.10/X display route fails | Not tested on a real EntryNav1 HMI; it needs a live layer manager and the real layer/surface IDs, which are unknown |

The Licence column matters. The NBT and EntryNav2 Android Auto cores are
PolyForm Noncommercial, not GPL or permissive. If we want a genuinely
open-source receiver we can reuse and publish, the GPL-3 CarPlay foundation
and the Unlicense/MIT CCPA protocol are the right starting points. The
PolyForm projects are valuable for documentation, protocol facts and test
ideas, but should not be copied into that code base.

### Recommended open-source build path

1. **Use a fork of `entrynav1-carplay` as the real direct-wired CarPlay
   probe.** Keep upstream `entry-carplay` as the protocol core and replace
   the mock functions in stages. Do not fork the GTK or QNX platforms. The
   project builds C99 against the old glibc and already has host tests.
2. **Write the EntryNav1 HAL in order of proof:**
   - display: first `--show` the known clip through the GStreamer 0.10/OMX/X
     path, then feed live CarPlay access units through the same sink;
   - audio: media output first with the unit's ALSA names, then the vMOST/audio
     source grant, microphone, prompts and calls;
   - input and geometry: touch, controller and the actual panel/coding values;
   - coexistence: udev/Apple-daemon hold, focus, reverse/PDC/warning yield and
     clean hand-back.
   The unchanged part remains the authenticated phone session, USB/NCM/
   AirPlay stack and protocol state machine.
3. **Keep the CCPA receiver as the separate permissive route for Android Auto
   or both platforms.** Its protocol layer is Unlicense and its host-side
   session is already designed around pluggable video/audio/input; only the
   EntryNav1 runtime adapters need replacing. It can share the same EN1
   display/input lessons without inheriting the NBT/EntryNav2 PolyForm code.
4. **Do not start by porting the NBT QNX platform.** The NBT projects have
   already been distilled into the Linux `entry-carplay` core. Porting them
   again would duplicate that work and add a platform switch.

If the retained `en1_carplay` binary was built from this same GPL core, its
source and notices would be needed before redistributing or modifying that
particular binary. The public upstream and the mock-HAL project give us a
clean path even if that private source is never supplied.

## Staged gates and stop conditions

### M0: runtime and display gate

Run only read-only probes, then the retained test clip. The display must be on
and working before the clip starts. Use the existing
`entrynav1_carplay_probe.py --gates display` path and record its JSON evidence,
the active display geometry and the `gst-launch-0.10` stderr.

**Pass:** the clip is visible on the HU screen, playback exits cleanly and the
normal HMI is still usable. **Stop:** if the picture is hidden, black, the
window manager covers it or the HMI does not recover. Debug that display path
before writing a receiver.

If the helper reports failure, the fallback manual pipeline to investigate is:

```sh
DISPLAY=:0.0 /opt/media/bin/gst-launch-0.10 \
  fdsrc fd=0 blocksize=4096 \
  ! video/x-h264,stream-format=byte-stream,alignment=au,width=800,height=480,framerate=30/1 \
  ! nv_omx_h264dec ! nv_gl_eglimagesink < /tmp/entry-carplay/prova-schermo.h264
```

Use the actual screen geometry rather than assuming 800x480. Capture the
resulting X window state and errors; do not change HMI files to make the
window fit.

### M1: prove the CCPA wired path on a PC first

Before bringing a receiver to the car, connect the adapter to a Linux host and
the phone to the adapter's female port. Verify the adapter's VID/PID and
interface, the host-side init/heartbeat, that a **wired** phone reaches phase 8
(projection), and capture a representative video SPS plus PCM. Test both
phone types if both are required. Record the exact CCPA hardware variant,
firmware and port layout; other adapters sold under similar names use a
different SoC, transport or feature set and are not interchangeable.

**Pass:** wired projection yields an H.264 profile the EntryNav1 OMX decoder
can handle (Baseline target), a usable resolution/frame rate, PCM, and a
recognized adapter/phone path without Wi-Fi. **Stop:** if only wireless
operation works, if the phone cannot drive the adapter's wired mode, or if the
stream needs High Profile/unsupported decode features. Do not paper over a
codec mismatch with an on-HU software transcode.

### M2: headless protocol bring-up on the HU

Stage a small receiver only in `/tmp`; do not install a service. Bring up USB
enumeration, interface claim, init, heartbeat and phase reporting with no
video or audio. **Pass:** the daemon survives at least several minutes, the
adapter stays enumerated, and logs show the expected phases. **Stop:** on
watchdog resets, endpoint stalls or re-enumeration loops.

### M3: video on the actual HU

Send captured/real H.264 through the M0 pipeline. Check first-frame time,
latency, dropped-frame handling, keyframe recovery and that the HMI recovers
when the receiver exits. **Pass:** a sustained, interactive picture with
acceptable input latency. **Stop:** if decode exceeds the T20 capability,
frames freeze after loss or the X window can't reliably own the foreground.

### M4: audio, microphone and input

Prove a tone, then media, navigation prompts, call audio and microphone
separately. Map touch and iDrive commands and test that the HMI regains input
after exit. Do not treat a video-only demonstration as a usable head-unit
application.

### M5: service and recovery

Only after M0-M4 pass, package logs, a supervisor and a rollback path. Stage
the executable in `/tmp` (the data partition's execute policy must be
respected), keep user data under a dedicated `/var/local/data` path rather
than signed firmware files, and prove a cold boot, phone unplug/replug and
clean service stop.

### M6: vehicle arbitration and safety

Before road use, prove reverse camera/PDC, warning messages, incoming-call
priority, audio-source return, steering-wheel controls, ignition cycles and a
way for the driver to exit the receiver. These have not been designed or
tested for the CCPA receiver. Until then it is a bench-only experiment.

## Decision guide

| Need | Recommended route |
|---|---|
| Wired CarPlay only, iPhone | Finish the existing direct-wired payload gates first. No dongle or Carlink port is needed for the phone connection. |
| Wired Android Auto and/or both platforms | Build the CCPA receiver after M0 and M1 pass. This is the route that matches the goal without requiring the HU to act as a USB device. |
| No external dongle and native wired Android Auto | Substantially harder. The stock AOAP/MirrorLink code and disabled `ceconn` Android plugin do not prove a working current Android Auto receiver or USB role switch. Keep this as a separate research track. |
| CarPlay/AA plus factory HUD navigation | Still a later HUD contract problem. A working CCPA receiver on the screen would not by itself provide OEM HUD integration. |

## Security and rollback notes

- SSH is required for the debug workflow, but it is a development state.
  Keep it on an isolated ENET link; do not expose it to public networks. The
  debug switch is persistent and must be restored to the field value when the
  research state is no longer needed.
- No service installation is justified until the manual display, audio and
  input gates pass. A failed receiver must leave the factory HMI usable.
- Back up coding before any vehicle-facing change that writes coding. The
  receiver itself should need no coding change; that is an advantage of using
  the existing phone and display paths.
- Do not copy the 010.006.019 HMI plugin or its installer to a 130.026.001
  unit. Its plugin ABI and paths differ.
- Phone battery/charging and the adapter's power draw must be measured on the
  armrest port. A data connection that slowly drains the phone is not an
  acceptable final result.

## Immediate next action

The first action on the car is **M0**, not a Carlink install:

```sh
PKG=/path/to/26-CAR-DEVELOPER-HANDOFF-2026-12-30/pkg
python3 "$PKG/scripts/entrynav1_carplay_probe.py" \
  --gateway 169.254.x.x --local-ip 169.254.y.y \
  --gates display --evidence reports/private/carlink-display-gate.json
```

The script's interactive question is essential: confirm the clip on the
physical display. In parallel, if an iPhone-only result is acceptable, run the
full direct-wired gate sequence; if Android Auto is required, buy/borrow a
CCPA only after arranging the M1 PC test.

## Addendum: a working third-party CarLink app would be a reference, not a drop-in

This section records an unverified lead: another developer is reported to have
their own Casto-CarLink-style application working on EntryNav1. That is not
the same as the commercial product. Casto's compatibility page on 2026-12-30
lists Casto CarLink for **NBT**, and explicitly lists Navigation Business /
EntryNav as **not yet** supported. A working custom app would therefore need
to be identified separately; it should not be conflated with the vendor
build, and the vendor binary/assets should not be copied without permission.

If the report is confirmed on a matching 130.026.001 unit, it is strong
evidence that the previously open integration steps can be solved on this
hardware. It would still not tell us how it was done. Before installing or
adapting anything, establish:

1. **Target and result.** Exact HWEL/BTLD/SWFL/HMI versions, phone model and OS,
   CarPlay or Android Auto, wired direct or through an adapter, and whether
   the picture, sound, microphone, touch and iDrive controls all worked.
2. **Launch method.** Root or unprivileged? systemd, HMI plugin, wrapper,
   coding change or temporary process? Which files were written, were any
   FIS-protected files touched, and what is the uninstall/recovery path?
3. **Display path.** X11/EGL window, a native layer, an HMI plugin or something
   else? How does it stay above/alongside the stock HMI, and how does it yield
   to reverse camera, PDC and warnings? What are the layer and input focus
   rules?
4. **Phone and audio path.** Does it use the head unit's Apple chip directly,
   an external CCPA-type adapter, or another transport? Which ALSA PCMs or
   vMOST source registrations provide media, prompts, calls and microphone,
   and who owns them?
5. **Input path.** evdev, X input, vMOST or another interface for touch and
   controller? How are coordinates scaled and how does the HMI regain focus?
6. **Reproducibility and safety.** Is there a binary/package or only a video?
   Can it run on a spare, start and stop cleanly, survive a cold boot and be
   removed? Was reverse-camera priority tested?

The first SSH session should collect the read-only baseline first: uname and
libc, mounts, running HMI/X/vMOST services, GStreamer plugins, ALSA
configuration, input devices and the display socket. Then run the existing
display clip gate before loading any third-party app. A candidate package
should be checksummed, its ELF dependencies inspected, started from `/tmp`
without enabling a boot service, and only installed after its writes and
rollback are understood. The app's demonstrated methods remain useful even if
its binaries are proprietary; a clean implementation of the same public
interfaces keeps our work independent of their release.
