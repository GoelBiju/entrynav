# Attribution and licence scope

This implementation combines work from more than one source. The attribution
is deliberately separated from the upstream MIT licence.

## First developer — BimmerSLO/entrynav1

The CLI structure, HSFZ/UDS transport, root-window flow and EVFS builder were
originally derived from the MIT-licensed
[BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) repository. This
first cut started from its initial release commit `70788f5`. The upstream
copyright and permission notice are reproduced in [LICENSE](LICENSE).

BimmerSLO subsequently published v1.0.0, including multi-version EVFS profiles,
a Tkinter GUI and the PSdZData-driven SSH Exploiter. Those later features are
not included in this first cut; they are described in the
[public upstream update](../docs/public-upstream-update-2026-12-30.md).

## Second developer — EVFS/coding handoff

The second developer's 130.026.001 tooling and private handoff supplied:

- the corrected EVFS construction that updates the TNC index branch and uses
  the stock-style CRC/no-EOS LZMA shape;
- the per-car F15A lookup and explicit recovery F15A handling;
- the DME charger-voltage gate;
- residual flash/CommunicationControl cleanup;
- the standalone finalize flow and stock-manager checks;
- the NCD/CPS and `/coding` backup/restore implementation; and
- the prepared assume-BTLD stock fallback.

Those portions are used with the owner's permission and with the contributor
credited as `lerngaertenforchheim`. The supplied handoff did not include a
separate licence file, so no licence claim is made here for those portions; the
upstream MIT licence in [LICENSE](LICENSE) should not be read as overriding the
second developer's terms.

## This research project

The corrected EVFS builder, known-size LZMA helper, restore-kit checker,
PuTTY-based shared remote layer, consolidated CLI integration and offline
tests were produced for this project and are maintained in
`GoelBiju/entrynav-research`.

No firmware, private key, root password, VIN, coding backup or raw vehicle
capture is included in this directory.
