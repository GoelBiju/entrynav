# EntryNav1 Android Auto: car-validation matrix

**Status:** P0 real-phone/IDEmu capture complete, 2027-01-02. P1 onward have
not been run; no physical Android Auto test has been run.

**Constraint:** existing Android phone and EntryNav1 hardware only. Wired USB.
No dongle, MMI box, extra screen or new head unit.

The first decoder run has its own detailed commands and evidence rules in the
[hardware test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md).
This document covers the wider sequence and what each result unlocks.

## Order of work

| Order | Test | Main question | Readiness |
|---|---|---|---|
| P0 | IDEmu + real phone capture | What H.264 profile does this phone send to the current client? | **Complete:** Samsung SM-S928B negotiated Baseline 3.1, 800×480, CAVLC, no 8×8/B frames |
| **P1** | **USB/AOA + hardware decoder baseline** | Does the physical EntryNav1 hardware decoder initialize and return frames? | **Next car session.** Kit and runbook ready |
| P1b | Read-only display/platform reconnaissance | Which layers and video planes own the stock display, and how do they change on HMI/camera transitions? | Needs a read-only ILM/display probe; no surface injection |
| P2 | Visible AA display and focus | What is the smallest change that shows AA without taking over the HMI layer? | Blocked on P1b and a candidate display path |
| P2 | Input ownership | Does the iDrive controller reach AA without also driving the hidden HMI? | Requires visible output for an unambiguous UI test |
| P2 | Audio routing | How does media, prompts, microphone and volume reach the car? | Full test needs a concrete A4A/JACK route in the AA client; current raw ALSA is a screening test |
| P3 | Launch and lifecycle | Does manual/DLT/menu launch, reconnect and clean exit work on the car? | Some tests can start after P1 |
| P3 | Camera, PDC and warning priority | Does every safety overlay win over AA and return cleanly? | Must precede any road use |
| P3 | Performance and stability | Is hardware or software decode usable at 800×480, and does it survive time/reconnects? | Requires visible output and decoder profile |
| P4 | Phone/cable compatibility | Which Android versions, vendors and AA versions work? | After one phone is stable |
| P5 | Persistence/install | Can the working chain survive a cold boot and be removed cleanly? | Last; never before safety and recovery are proven |
| Later | AA navigation metadata → HUD | Can turn instructions be fed to MOST FBlock 0x82? | Separate feature after a stable on-screen AA session |

## P0 — IDEmu profile capture before the car

The cheapest way to avoid wasting a car session is to capture the real phone's
AA stream in the public IDEmu EntryNav1 environment first.

- Run the current `en1_aa` release with the phone connected through the
  configured IDEmu/developer-head-unit path and set `EN1_AA_DUMP_H264`.
- Capture the SPS/PPS and run `tools/analyze_aa_h264_dump.py`.
- Record phone, AA version and whether the stream is Baseline or
  CABAC/8×8/High.

**Completed 2027-01-02:** the Samsung SM-S928B session produced a
1,047,601-byte dump with 1,476 picture starts (1 IDR, 1,475 P, 0 B). SPS/PPS
and ffprobe agree on Baseline Profile 3.1, 800×480, CAVLC, no 8×8. This is
inside the measured T20 hardware envelope, so the car test is now a hardware
decode/pixel-validation test rather than a search for the phone's profile.
This is real-phone/emulated-HMI evidence, not a car result. Repeat P0 only
if changing the phone or Android Auto version.

## P1 — the next car session: decoder and transport

Use the [hardware test plan](entrynav1-android-auto-hardware-test-plan-2027-01-02.md)
exactly. The short version is:

1. Record the starting HMI/USB/process state and SoC/device-tree evidence.
2. Run `en1_aa_hw` with the H.264 dump enabled, no `EN1_ILM_LAYER`, no boot
   service.
3. Stop and inspect: AOA connection, `[AA-NVOMX]` messages,
   `[AA-VID] decoded frame #1`, log, dump, CPU samples and stock HMI.
4. Run `en1_aa` (OpenH264) separately with the same phone for comparison.
5. Bring back the dump and logs for profile/pixel analysis.

**What this session can settle:**

- whether Android Auto's USB AOA path works on the real USB host;
- whether the NVIDIA decoder initializes and returns frames;
- whether the T20 decoder handles the captured Baseline/CAVLC stream;
- whether OpenH264 works as a fallback and how much CPU it uses;
- whether the stock HMI remains intact after the client exits.

**What it cannot settle:** correct decoded pixels, visible display
integration, audio, microphone, iDrive ownership, camera priority or
long-term stability. Do not call the result “AA working” on the strength of a
decoder log alone.

While the unit is already in the test state, capture the low-risk
platform data listed in the test plan. Do not inject a surface, attach a
layer, reconfigure ALSA or start experimenting with audio in the same run.

## P1b — read-only display reconnaissance

This should come before another attempt to display AA. It must not create or
attach surfaces.

Collect, with a dedicated read-only `libilmClient` probe and existing root
access:

- layer IDs on display 0, their properties, source/destination geometry,
  visibility, opacity and render order;
- surface IDs and which layers own them;
- changes while the stock HMI moves between main pages;
- changes when the car enters reverse and the stock RVC/PDC is shown
  (stationary only), and after it clears;
- HMI process state and focus indications during those transitions.

The CarPlay display findings summarized in the
[Android Auto avenues analysis](entrynav1-android-auto-avenues-2027-01-02.md)
recorded eight stock ILM layers, but they also showed that adding a test
surface to the HMI layer made the screen black, and a newly created
`0x800A0000` layer stayed black. The next step must be an observation of the
real display ownership model, not another guessed layer insertion.

Also investigate the CIC-derived hypothesis that vehicle video belongs on a
separate YCbCr hardware plane rather than the RGB HMI layer. That is
first-hand for CIC and unproven on EntryNav1. The goal of P1b is to determine
whether EntryNav1's `CExternalPlayerController`/video path offers such a
plane and how the stock RVC uses it.

**Gate:** a documented layer/video-plane map with visibility transitions and
a candidate path that does not touch the HMI layer. “The list looked like
this last time” is not enough.

## P2 — visible display and focus

Once a candidate display path exists, the first visual test should use:

- a dedicated layer or video plane, never the HMI layer;
- a known full-screen AA session;
- a controlled start from SSH or the existing DLT menu watcher;
- one way back: `MENU`, `SIGUSR2`, or process termination.

Checks:

1. AA is visible at the correct size/orientation and updates.
2. The HMI remains present underneath and returns immediately after exit.
3. `MENU`/hide leaves audio and navigation alive if that path is implemented.
4. A second start works after a clean exit.
5. No stale surface remains after process exit.
6. HMI focus state and layer order are recorded before, during and after.

**Gate:** a repeatable visible AA session with a clean return to the stock
HMI. No camera test until this passes. Do not compare decoder performance
from a session that only had a black picture.

## P2 — input ownership and key coverage

Run only with a visible AA UI so the result is unambiguous.

- rotary steps: left/right, up/down, press, tilt and hold;
- MENU/BACK/HOME and media keys;
- steering-wheel/phone keys where the vehicle exposes them;
- key press and release, including a held key;
- each control while stock HMI is behind AA;
- process exit and the stock HMI's controller state afterward.

Record both paths:

- what AA receives (TV input events / `micro_aap` logs);
- what the stock HMI does behind it.

The current client has known gaps: `micro_aap` does not announce some keys,
and the controller still reaches iDrive behind the picture. This test should
confirm whether those are the first fixes. The target is not merely “the AA
menu moves” but “AA receives the event, the hidden HMI does not, and a clean
hand-back leaves no stuck key state.”

## P2 — audio path

First do a short screening test of the current ALSA path, then stop if it is
silent. Do not spend a whole car session guessing device names.

The real integration target is the route already demonstrated by the CarPlay
project on this same unit: A4A source publication, the F4/CM chain, JACK
output and the AudioRoutingManager connection. That helper source is still
not published. A raw `dev_a4a` device name is not evidence that the volume
knob or speaker routing works.

A second, later-reserve idea from the BimmerSLO roadmap thread is a
BT-A2DP loopback bridge (Xander's proposed `bt-a2dp-bridge` module). It would
take the easier Bluetooth media path instead of the vMOST/A4A register route.
It is not in the public AA tree and has no on-car evidence; if the A4A route
cannot be made to work, it would need its own latency, codec, volume/focus,
call-priority and coexistence tests.

Once a concrete AA audio path exists, test in this order:

1. media playback through the car speakers;
2. left/right channel order and pitch/clock stability;
3. volume knob and mute;
4. Android Auto navigation prompts over media (ducking, resume);
5. microphone capture through `EN1_ALSA_MIC`;
6. Google Assistant/voice search if the phone supports it;
7. incoming-call and phone-audio priority, including Bluetooth coexistence;
8. exit to the stock radio/Bluetooth source with no stuck JACK/ALSA client.

**Gate:** audible, stable media and prompts through the car’s normal volume
control, plus a working microphone, before this is called usable. Keep the
volume low and the car stationary.

## P3 — launch and lifecycle

Test these separately so a failure does not obscure the display or audio
result:

- manual SSH launch;
- existing DLT menu watcher / `en1_aa_menu` trigger;
- `start`/`stop` scripts and one clean restart;
- phone unplug/replug and `--reconnect`;
- phone reboot/AA restart;
- `MENU`/background and return;
- graceful and abrupt shutdown: stop while media is active and observe whether
  the phone sees a clean session end, whether AA restarts cleanly and whether
  any stale session/notification remains. The IDEmu run's shutdown log
  contains `[AA] sending graceful ByeByeRequest`, so the release does attempt
  a graceful goodbye; its README's “No goodbye” limitation is stale.
  The physical USB behavior still needs verification;
- interface restart/head-unit sleep or ignition cycle, later;
- process exit leaves HMI, USB and display services usable.

A DLT launcher and a persistent service are not the same thing. Do not install
a boot service until the display, input and safety gates pass.

## P3 — camera, PDC, warnings and focus priority

This is a mandatory safety gate before any road use.

- Reverse camera and PDC at standstill: the stock image must win.
- Warning popups and other stock overlays: they must win or suppress AA.
- Incoming calls and Bluetooth audio interactions: audio and UI priority must
  be explicit.
- After the overlay clears: AA either resumes cleanly or stops, never shows a
  stale frame that conceals a camera warning.
- Manual `car on`/`car off` control must work; automatic detection is
  currently absent from the AA client.

Record stock layer visibility and focus transitions during each case. Do not
infer safety from the fact that an AA picture was visible in a static test.

## P3 — performance and stability

Once visible output and the decoder path are known:

- Compare `en1_aa_hw` and `en1_aa` at the same resolution, content and phone.
- Record picture rate, CPU load, memory and temperature over 15, 30 and
  60-minute stationary sessions.
- Measure input-to-visible-update latency; a frame counter alone is not
  enough.
- Test repeated unplug/replug, HMI hide/resume and overlay transitions.
- Watch for growing memory, dropped frames, HMI watchdog events, USB resets
  and stuck processes.
- Repeat with a second phone/AA version only after the first is stable.

The target is not the highest possible frame rate. It is a stable,
input-responsive 800×480 session that leaves enough CPU for navigation,
audio and safety services.

## P4/P5 — compatibility, persistence and installation

After P2/P3:

- multiple Android vendors/AA versions and known-good data cables;
- pairing/auto-connect behaviour, including the fact that pairing state has
  previously been volatile in `/tmp`;
- cold boot, sleep/wake and ignition cycles;
- a supervised service with bounded restarts;
- clean uninstall and restoration of the stock display/audio/input state.

No EVFS flash, firewall change or persistent HMI plugin is needed for these
tests until the persistent install is deliberately being tested.

## What to record in every car test

- release commit, binary SHA-256 and exact options/environment;
- phone model, Android version, Android Auto version, cable;
- starting HMI/USB/process state;
- commands and timestamps;
- logs, H.264 dump, layer list, ALSA/USB state and CPU samples;
- whether the display returned to the stock HMI;
- what was cleaned up, and what remains in `/tmp`;
- explicit distinction between **returned a frame**, **correct pixels**,
  **visible and controllable** and **safe in the car**.

The first priority remains an unambiguous P1 result. The rest of this matrix
is deliberately ordered so that later failures can be attributed to one
component instead of being hidden inside a single “AA test.”
