# Attribution and licence scope

This implementation combines work from more than one source. The attribution
is deliberately separated from the upstream MIT licence.

## First developer — BimmerSLO/entrynav1

The CLI structure, HSFZ/UDS transport, root-window flow and EVFS builder come
from the MIT-licensed
[BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) repository. This
implementation uses the latest v1.0.0 EVFS builder (three profiles; the
130.026.001 output is `a44b39…`). The upstream copyright and permission notice
are reproduced in [LICENSE](LICENSE). The newer Tkinter GUI and PSdZData-driven
SSH Exploiter are not included in this first cut; they are described in the
[public upstream update](../docs/public-upstream-update-2026-12-30.md).

## Second developer — EVFS/coding handoff

The second developer's 130.026.001 tooling and private handoff supplied:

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

The restore-kit checker, PuTTY-based shared remote layer, consolidated CLI
integration and offline tests were produced for this project and are maintained
in `GoelBiju/entrynav-research`. The project's alternative EVFS builder for the
second developer's `2e575f98…` variant and its known-size LZMA helper remain in
the research `tools/` directory for evidence; they are not used by this
implementation.

No firmware, private key, root password, VIN, coding backup or raw vehicle
capture is included in this directory.
