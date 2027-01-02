# EntryNav1 CarPlay: next actions for the 2027-01-02 best run

**Basis:** `entrynav-dev/entrynav1-carplay` main `d6b19a0`, 2027-01-02.

The latest live run demonstrated audible CarPlay audio, a responding volume
knob, moving video and iDrive input together on one F31 at 15 fps. This is
the best result so far. The priority is now reproducibility, then correctness
and safety.

## Stop line

Do not treat this as a finished or daily-driver installation yet. The public
tree cannot reproduce the winning run without unpublished helper code, and
the chain is still non-persistent.

## P0 — publish what made the best run work

- [ ] **Publish the AuxIn 24.0C replacement.** Add the source for the
  replacement at FBlock `0x24` instance `0x0C`, its protocol/state machine,
  orchestrator, safety timer and cleanup path. It must cover the F4.01.103
  CreateConnection → SourceActivity → F4.01.107 PhysicalAllocateEvo chain,
  DeAllocate/RemoveConnection, the real returned channel stream, duplicate
  request handling and cleanup. It is currently only at a private working
  path, not in the repository. Add its host protocol/state tests and ARM
  cross-build.
- [ ] **Publish the bridge actually used live.** Add `vmost_bridge_be` (or
  rename/replace the committed tool) with big-endian F4 payloads, target
  address `0xffff` and F4.01/F4.02 shadow registration. The committed
  `decoder/tools/vmost_bridge.c` still uses the old little-endian layout,
  address 0 and no F4.01 shadow.
- [ ] **Update the audio bridge models and tests.** Correct the existing
  26/26 host tests and the offline Evo/dealloc model to the big-endian wire
  format, address `0xffff` and F4 shadows. Publish the resulting artifact
  hashes.
- [ ] **Publish one exact bring-up script** for the working configuration:
  daemon flags (`--maxfps 15`, two decoder threads, ALSA/JACK, `--audio-main
  dev_a4a`, `--audio-alt null`, `--audio-mic dev_mic`, `--vmost-mode none`),
  auxin24c start/stop, CM connection `0x0100`, HMI plugin, RHMI proxy,
  persistent E5 bridge, pairing-state path, ordering/timing, watchdog and
  full restoration. A clean checkout plus the user-supplied third-party
  bundle should reproduce the run.
- [ ] **Integrate that chain into the installer/service.** The current
  `ssh-install`/0.10.0 installer is an earlier video-decoder route; it does
  not install AuxIn24c, the persistent input bridge or this audio route.
- [ ] **Reproduce from a clean public checkout on the bench.** Record the
  exact source hashes, command sequence, and a minimal audio/video/input
  evidence package that others can compare. This is the gate that turns the
  author report into an independently reproducible result.

If the private helper cannot be published for licensing/provenance reasons,
state that explicitly and commission a clean implementation from the
documented F4/CM/24.0C protocol rather than leaving the README implying the
source is complete.

## P1 — close the functional unknowns revealed by the run

- [ ] Explain why the CM table entry `0x0100` became `0xC7` status 0 while
  HMI still showed `[EAudioSource] 55` and JACK stayed connected, without a
  DeAllocate/RemoveConnection observed by the helper. Do this before any
  installer work.
- [ ] Explain the second ResultAck to the CM build.
- [ ] Verify audio channels, not just “sound”: purpose-built left/right
  tones against the reversed JACK mapping (`out_000 → playback_2`,
  `out_001 → playback_1`), actual iPhone source rate (44.1 vs 48 kHz),
  resampler quality, clipping, volume range and mute.
- [ ] Test media, navigation prompts, Siri, phone calls and the microphone.
  The best run established music and a responsive volume knob only.
- [ ] Make and measure a real low-latency video configuration. The current
  reference is 15 fps/two threads and was rated “not completely fluid”.
  Compare 20 fps/two threads and 20 fps/one low-delay thread, measure
  input-to-picture latency end-to-end and watch for the prior ALSA-related
  video artifacts.
- [ ] Verify pairing persistence across a head-unit reboot. The last run
  needed the Trust dialog again because the pairing had been lost; state is
  under `/tmp`.
- [ ] Test reverse camera/PDC/warning priority, input hand-back, and that the
  HMI/ceconn/stock AuxIn services are healthy after exit. Check service
  start/crash-loop guards, cold boot and full uninstall.
- [ ] Test a second cold boot and a longer session. The winning run was only
  about four minutes.

## P2 — fix the public record and use the new review offers

- [ ] Reconcile the README and `docs/TEST-STATUS.md`. Their top-level current
  status now says audio works, but lower “Not verified/open” and historical
  sections still say “no audio” and “replacement not live-tested.” Mark
  historical text consistently and make one current status authoritative.
- [ ] Refresh the knowledge-base manifest and counts for the newest live
  note. New live notes were added after the imported manifest snapshot.
- [ ] Review and merge **PR #2** (evdev touch loop fix; two tool warnings),
  rebased onto the current head.
- [ ] Adopt **issue #4**'s independent test cases: ARM QEMU 60/60
  byte-exact h264sb reproduction, fragmented AUs, generation-change stale
  frames, mid-GOP/IDR flush cases. Ask for the runner or a patch and put it
  in CI.
- [ ] Evaluate **issue #5**'s decoder contribution by asking for a patch,
  stream set, ABI/build details and offline benchmark. It has no live-car
  validation yet; compare it against the current h264sb path rather than
  treating it as proven.
- [ ] Keep the third-party native daemon/HMI plugin boundary explicit: no
  binaries in the repo; user must supply their own copy. The clean GPL
  `carplay-en1` + upstream `entry-carplay` route remains separate and not
  yet end-to-end tested.

## P3 — broaden only after the bench gate

- [ ] Re-test on a second 130.026.001 unit and then an F34/other HWEL unit.
- [ ] Other screen sizes, SW branches, iPhones and iOS versions.
- [ ] MINI/non-navigation variants (issue #3) only with the correct branch
  and assets.
- [ ] Document the final installer, recovery, uninstall and rollback path.

## What can be done without a car

Source publication, bridge/endianness correction, host/ARM tests, installer
integration, documentation reconciliation, issue/PR triage, and CI test
adoption. The actual best-run reproduction, channels, latency, prompts,
calls, microphone, persistence and camera safety require the F31 bench or
another matching unit.
