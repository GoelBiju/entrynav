# EntryNav1 research

Owner-authorised, evidence-led research into the first-generation BMW
`HU_ENTRYNAV` head unit (EntryNav1, Magneti Marelli / NVIDIA Tegra) in a 2015
BMW 318d. The immediate objective is to find a reproducible route to a shell;
no shell or root exploit has been achieved yet.

## Status — 2026-12-29

- No public, verified EntryNav1 shell/root exploit was found in the reviewed
  sources.
- F028 debug activation is gated by session `0x60` plus L5 RSA signing and is
  not available with offline E-Sys/PSdZData.
- CAFD `TRACE=01` enables hybrid field mode (direct USB-Ethernet plus DLT),
  not debug mode or SSH.
- The strongest software lead is the KISU update/recovery staging path. The
  official 110-branch `post_inst.scr` trusts files found under
  `/aufs/kisu/install_area/`; reachability before signature verification is
  still unknown.
- The next on-car experiment is the direct USB-Ethernet test after reading the
  exact installed software inventory.

## Start here

1. [Identifying your unit](docs/identifying-your-unit.md) — read the installed
   HWEL, BTLD, CAFD and SWFL inventory with a read-only ENET connection, and
   understand which tools are optional.
2. [Shell-access assessment](docs/shell-access-assessment.md) — evidence table,
   route scorecard, DLT caveat, and the direct-interface test runbook.
3. [Attack-vector assessment](docs/attack-vectors.md) — current hypotheses for
   HFS+, media parsers, DLT/network services, KISU update/recovery and hardware.
4. [Research log](docs/research-log.md) — dated work record and open questions.

## Repository layout

```text
docs/
  identifying-your-unit.md
  shell-access-assessment.md
  attack-vectors.md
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
