# EntryNav1 research

Owner-authorised, evidence-led research into the first-generation BMW
`HU_ENTRYNAV` head unit (EntryNav1, Magneti Marelli / NVIDIA Tegra) in a 2015
BMW 318d. The immediate objective is to find a reproducible route to a shell;
no shell or root exploit has been independently verified by this project yet.

## Status — 2026-12-29 (reported stable root SSH via EVFS patch + switch)

- **Strongest reported result — not yet independently verified:** a private
  bench-session summary describes patching EVFS `00002465`'s
  `debug_mode_manager` to force its debug branch, reflashing the modified EVFS
  through a captured UDS sequence, booting with a stock SWE descriptor and
  `CheckMemory` mismatch, and obtaining persistent root SSH on ENET. A second
  screenshot reports the stable phase: with root from that boot, the reporter
  wrote two raw debug bytes `04 86` (`0x0486`) to
  `/var/opt/firewall/switch`, restored the original setuid-root
  `debug_mode_manager` binary, rebooted, and root SSH returned under the stock
  manager with no reboot loop. Exact bytes, offsets, raw logs, the switch
  ownership/mode and the UDS recipe are not yet available to this project. See
  [evfs-debug-patch-assessment.md](docs/evfs-debug-patch-assessment.md).
  This would bypass F028/L5, HFS+, KISU and the USB dongle, but requires
  firmware-write/programming access and a bench restore path.

- **E-Sys precondition:** the developer further reports that the EVFS patch is
  only manageable after first flashing with E-Sys, because the SWFL versions
  must match. It is not yet clear whether that is needed for version alignment,
  programming-session authorisation, or both. The exact questions to collect
  are in
  [evfs-reproduction-information-request.md](docs/evfs-reproduction-information-request.md).
  Do not perform an E-Sys flash on the car until the target I-Step and minimal
  module set are known.

- **Owner unit baseline:** read-only ENET F101 identified HWEL `00001703`
  `004.002.001`, BTLD `00001ABA` **130.026.001**, CAFD `00000DED` `003.015.041`
  and 24 SVK records across the 130.026.001 software branch. See
  [owner-unit-baseline.md](docs/owner-unit-baseline.md).

- No public, independently verified EntryNav1 shell/root exploit was found in
  the reviewed sources. The EVFS-patch result above is a private second-hand
  report, not public confirmation.
- F028 debug activation is gated by session `0x60` plus L5 RSA signing and is
  not available with offline E-Sys/PSdZData.
- CAFD `TRACE=01` enables hybrid field mode (direct USB-Ethernet plus DLT),
  not debug mode or SSH.
- If the EVFS report reproduces on 130.026.001, direct firmware patching is the
  leading route. Otherwise the most concrete known-vulnerability lead is a
  crafted HFS+ image against CVE-2012-2319 in the old kernel's directory
  handling, conditional on the exact vendor kernel lacking the fix. The KISU
  update/recovery staging path remains the strongest design-flaw lead; the
  official 110-branch `post_inst.scr` trusts files found under
  `/aufs/kisu/install_area/`.
- The next on-car experiment is now conditional: if the programming/flash
  capability can be obtained, validate the EVFS patch on a spare; otherwise
  continue the direct USB-Ethernet test.
- The earlier “SSH via re-signed SWFL” discussion is **still unverified for
  EntryNav1**. It describes a firmware re-signing capability that would need
  BMW's private package-signing key or a verifier flaw; it is not an L5 bypass
  or a public method. The newer EVFS report above is a different mechanism:
  the stock descriptor was preserved and the write path accepted a mismatch.
  EN2/EntryEvo SSH tools do not apply to our EN1 unit.

## Start here

1. [Identifying your unit](docs/identifying-your-unit.md) — read the installed
   HWEL, BTLD, CAFD and SWFL inventory with a read-only ENET connection, and
   understand which tools are optional.
2. [Owner unit baseline](docs/owner-unit-baseline.md) — confirmed SVK and what
   the 130.026.001 branch means for the active research.
3. [EVFS debug-patch report assessment](docs/evfs-debug-patch-assessment.md) —
   the claimed modified-EVFS direct flash and root SSH, with its evidence gaps
   and safety prerequisites.
4. [EVFS reproduction information request](docs/evfs-reproduction-information-request.md)
   — the versions, pre/post inventories, E-Sys/I-Step details and flash handoff
   needed to reproduce the result safely.
5. [Shell-access assessment](docs/shell-access-assessment.md) — evidence table,
   route scorecard, DLT caveat, and the direct-interface test runbook.
6. [Attack-vector assessment](docs/attack-vectors.md) — the reported EVFS
   direct-flash chain, plus HFS+, media parsers, DLT/network services, KISU
   update/recovery and hardware hypotheses.
7. [Experiment register](docs/experiment-register.md) — itemized tests, evidence
   grades, success signals and stop conditions.
8. [MINI-EntryNav1-CarPlay assessment](docs/external-carplay-lab-assessment.md)
   — what the new public CarPlay lab did and did not demonstrate.
9. [130.026.001 artifact request](docs/artifact-request-130.026.001.md) — the
   minimal kernel/rootfs files needed from an authorised full data set.
10. [Research log](docs/research-log.md) — dated work record and open questions.

## Repository layout

```text
docs/
  identifying-your-unit.md
  owner-unit-baseline.md
  shell-access-assessment.md
  attack-vectors.md
  experiment-register.md
  evfs-debug-patch-assessment.md
  evfs-reproduction-information-request.md
  external-carplay-lab-assessment.md
  artifact-request-130.026.001.md
  research-log.md
tools/
  hu_direct_probe.py
tests/
  test_hu_direct_probe.py
third_party/
  entrynav1-recon/
reports/
  private/            # live output; Git-ignored except for .gitkeep
```

### Tools

The read-only inventory helper is the vendored, MIT-licensed
[entrynav1-recon](third_party/entrynav1-recon/README.md) script:

```sh
python3 third_party/entrynav1-recon/en2_recon.py \
  --out reports/private/en2_recon.json
```

It reads UDS DID `0xF101` through the FEM gateway and decodes the installed
SVK. It is read-only and does not code, flash or attempt SecurityAccess. Its
output contains VIN and serial numbers; keep it private.

The direct-HU probe has no third-party dependencies:

```sh
python3 tools/hu_direct_probe.py --help
python3 -m unittest tests/test_hu_direct_probe.py -v
```

It is intended for the later `TRACE=01` test over `192.168.0.2` with a DUB-E100
or AX88772B adapter in the armrest USB port. It only performs TCP connects,
optional passive banner reads, one well-formed DLT version query and passive
DLT capture. See the assessment's runbook before using it.

## Data handling

Do not commit VINs, serial numbers, raw vehicle captures, credentials,
coding/FA/SVT backups, PSdZData, downloaded BMW update archives or extracted
proprietary firmware. Those belong in the ignored `reports/private/` or in a
separate offline analysis workspace. Public write-ups should contain only
sanitised observations, component identifiers and hashes.

The project is unaffiliated with BMW, Magneti Marelli, NVIDIA or the authors of
the third-party research linked from the assessment.
