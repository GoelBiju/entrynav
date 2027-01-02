# EntryNav1 CarPlay research

**Status date:** 2027-01-02. The direct wired CarPlay work has a physical-car
result on one F31; the wider open-source HAL route is not end-to-end tested.

## Latest live result

On 2027-01-02, the F31 (130.026.001, 800×480) demonstrated **CarPlay audio, a
responding volume knob, moving video and iDrive input together** for the
first time. The run was about four minutes, used 15 fps with two decoder
threads, and decoded 858 frames. The tester rated the picture not completely
fluid but the best attempt so far.

The reference chain uses:

- the maxFPS-patched native daemon, software video decoder and 130 HMI bundle;
- ALSA/JACK with `--audio-main dev_a4a`, `--audio-alt null`,
  `--audio-mic dev_mic`, and `--vmost-mode none`;
- an AuxIn 24.0C replacement at FBlock `0x24.0C`, CM connection `0x0100` and
  the F4 CreateConnection/SourceActivity/PhysicalAllocateEvo sequence;
- `rhmi_proxy` plus a persistent big-endian `vmost_bridge_be` for input.

The prior 2027-01-01 video-only session had already run for about 45 minutes
at 20 fps/two threads with clean picture and working input, but no audio.

## What remains open

- The AuxIn 24.0C replacement and big-endian persistent bridge used in the
  best run are **not published** in the CarPlay repository. Its tracked
  `vmost_bridge.c` still models the old little-endian F4 layout.
- The chain is staged under `/tmp`, not persistent; no production installer
  exists.
- A CM entry `0x0100` changed to `0xC7` status 0 without a seen DeAllocate,
  and the run returned two ResultAcks.
- Fluidity and end-to-end latency are not yet acceptable; voice, navigation
  prompts, calls, microphone, camera/PDC priority, long sessions and other
  units remain untested.
- The working third-party daemon/HMI plugin bundle is absent from the public
  tree. The public GPL `carplay-en1/` HAL is a separate route and still has
  not run end-to-end on a head unit.

The CarPlay measurements also established that the target's T20-family
hardware decoder produces black frames for Main/CABAC and High-profile
streams; the iPhone's High/CABAC/8×8 stream therefore needs the software
decoder.

## Documents

- [App packaging and USB delivery plan](../../apps/README.md) — future
  service-bundle model for projection stacks; the current CarPlay chain is
  non-persistent research code and is not yet packaged.
- [CarPlay next actions, 2027-01-02](entrynav1-carplay-next-actions-2027-01-02.md)
  — prioritized publication, reproducibility, correctness, performance and
  safety work after the best run.
- [Cross-project CarPlay/Android Auto review](../entrynav1-project-review-2027-01-01.md)
  — repository comparison, evidence levels and open questions.
- [Android Auto avenues analysis](../android-auto/entrynav1-android-auto-avenues-2027-01-02.md)
  — shared audio/input/display findings and the separate AA route decision.

The project's public `entry-carplay`/`carplay-en1` work is separate from the
third-party native bundle. A host build or mock HAL result does not prove the
live car chain; the missing auxiliary sources above remain the reproducibility
priority.

## Research record

- **2027-01-01:** the current project repository became
  `entrynav-dev/entrynav1-carplay` (then reached through the earlier names).
  A clean 20 fps/two-thread video-only session ran about 45 minutes with
  input, but no audio; 25/30 fps and one/three-thread settings were not usable.
- **2027-01-02:** a short live run demonstrated all four core functions
  together. The earlier audio conclusion was corrected: F4 payloads are
  big-endian, and the stock AuxIn 24.0C rejects the CarPlay-mode iPhone as a
  ready Apple USB device, so the replacement source matters.
- **2027-01-02:** the best-run notes, the need to publish the helper sources
  and the remaining CM/ResultAck questions were recorded in the next-actions
  document. No additional head unit or phone was contacted for these reviews.
