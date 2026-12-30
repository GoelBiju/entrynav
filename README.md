# EntryNav1 research

Owner-authorised, evidence-led research into the first-generation BMW
`HU_ENTRYNAV` head unit (EntryNav1, Magneti Marelli / NVIDIA Tegra) in a 2015
BMW 318d. The immediate objective is to independently reproduce and validate
the developer's EVFS-patch route to root SSH on a bench unit; no shell has yet
been independently verified by this project.

## Status — 2026-12-30 (developer evidence confirms method on one bench unit)

- **Developer evidence received and checked:** a 13-file sanitized evidence
  archive (all 12 manifest hashes verified) plus a report show one bench EN1
  going from a temporary EVFS debug-manager patch to stable root SSH under
  stock code. The initial patched EVFS was written through raw HSFZ/UDS and
  deliberately left a `CheckMemory` mismatch. Root was then used to write
  `/var/opt/firewall/switch` = raw bytes `04 86`, restore the original setuid
  `debug_mode_manager-3.9.0` in place, and reboot. The stock manager read the
  separate ext4 `/var` mount and selected debug mode. SSH returned across
  reboots and later E-Sys coding; FIS was reported clean. See
  [evfs-evidence-assessment-2026-12-30.md](docs/evfs-evidence-assessment-2026-12-30.md).
  This bypasses F028/L5, HFS+, KISU and the USB dongle, but still requires a
  temporary firmware write and a bench restore path.

- **E-Sys question resolved:** E-Sys was **not** a version-alignment or
  programming-authorisation prerequisite. The successful unit already had the
  exact 130.026.001 inventory. E-Sys was used to capture the EVFS PDU sequence
  and later to repair CAFD/SVK state left incomplete by earlier manual
  experiments. The patched image itself was written by a raw UDS client with
  L3 authentication. The BTLD `00001ABA` L3 key was subsequently supplied
  privately and passed the developer client's captured-response self-test
  (the key file itself is not committed). Our car's relevant
  HWEL/BTLD/CAFD/EVFS/AFS/APPKERN and 18 SWFL
  versions match; the `00001DDF` navigation metadata version differs and our
  car already has no extra `TYPE_C0` entries. See
  [psdzdata-verification-2026-12-30.md](docs/psdzdata-verification-2026-12-30.md)
  for the current bench-validation status.

- **PSdZData v4.63.11 verified:** the F30 EntryNav1 subset contains EVFS
  `00002465 130.026.001` with the exact developer stock SHA-256
  `6ed24c48…33eb7`. Its `debug_mode_manager-3.9.0` is 29,052 bytes with SHA-256
  `85d94a16…09fc4`, matching both the developer and the FIS MD5/mode record.
  The reported patch bytes reproduce the developer's patched manager hash
  `0ed3d47b…3a8c0`. Offline rebuilding and extraction validation are recorded
  in [psdzdata-verification-2026-12-30.md](docs/psdzdata-verification-2026-12-30.md).
  The BTLD `00001ABA` L3 key was supplied privately and validated. Deriving it
  via the public extractor would still require two logo images from an E-Sys
  `resource.jar`; those are absent locally, but the supplied key passed the
  captured-response self-test, so no derivation is now needed.

- **Owner unit baseline:** read-only ENET F101 identified HWEL `00001703`
  `004.002.001`, BTLD `00001ABA` **130.026.001**, CAFD `00000DED` `003.015.041`
  and 24 SVK records across the 130.026.001 software branch. See
  [owner-unit-baseline.md](docs/owner-unit-baseline.md).

- No public, independently verified EntryNav1 shell/root exploit was found in
  the reviewed sources. The EVFS result above is one developer bench unit with
  raw logs and scripts, not yet our own or a second team's reproduction.
- F028 debug activation is gated by session `0x60` plus L5 RSA signing and is
  not available with offline E-Sys/PSdZData.
- CAFD `TRACE=01` enables hybrid field mode (direct USB-Ethernet plus DLT),
  not debug mode or SSH.
- The EVFS route now has a developer reproduction on a matching 130.026.001
  bench unit. Our exact EVFS/manager hashes and patch are now verified, and the
  L3 key is validated; bench reproduction is still outstanding.
  If that path stalls, the most concrete known-vulnerability lead is a
  crafted HFS+ image against CVE-2012-2319 in the old kernel's directory
  handling, conditional on the exact vendor kernel lacking the fix. The KISU
  update/recovery staging path is the strongest **non-EVFS** design-flaw lead;
  the official 110-branch `post_inst.scr` trusts files found under
  `/aufs/kisu/install_area/`.
- Do not test the EVFS flash on the daily car. All offline cryptographic
  inputs are now available. The next stage is to bench-test the independently
  rebuilt EVFS candidate and adapt the raw-UDS client for a spare unit with a
  restore path.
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
4. [Developer evidence assessment](docs/evfs-evidence-assessment-2026-12-30.md)
   — what the new report, logs and scripts confirm, what they do not, and the
   remaining dependencies for our car.
5. [PSdZData verification and offline rebuild](docs/psdzdata-verification-2026-12-30.md)
   — the independently verified EVFS/manager hashes, the rebuilt candidate,
   the L3-key validation and the remaining bench requirements.
6. [EVFS reproduction information request](docs/evfs-reproduction-information-request.md)
   — the retained original checklist, now mostly answered; remaining questions
   are F15A portability, bench reproduction and second-unit confirmation.
7. [Shell-access assessment](docs/shell-access-assessment.md) — evidence table,
   route scorecard, DLT caveat, and the direct-interface test runbook.
8. [Attack-vector assessment](docs/attack-vectors.md) — the reported EVFS
   direct-flash chain, plus HFS+, media parsers, DLT/network services, KISU
   update/recovery and hardware hypotheses.
9. [Experiment register](docs/experiment-register.md) — itemized tests, evidence
   grades, success signals and stop conditions.
10. [MINI-EntryNav1-CarPlay assessment](docs/external-carplay-lab-assessment.md)
   — what the new public CarPlay lab did and did not demonstrate.
11. [130.026.001 artifact request](docs/artifact-request-130.026.001.md) —
   historical request, largely fulfilled by the verified local PSdZData set.
12. [Research log](docs/research-log.md) — dated work record and open questions.

## Repository layout

```text
docs/
  identifying-your-unit.md
  owner-unit-baseline.md
  shell-access-assessment.md
  attack-vectors.md
  experiment-register.md
  evfs-debug-patch-assessment.md
  evfs-evidence-assessment-2026-12-30.md
  evfs-reproduction-information-request.md
  psdzdata-verification-2026-12-30.md
  external-carplay-lab-assessment.md
  artifact-request-130.026.001.md
  research-log.md
tools/
  evfs_patch_builder.py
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

The offline EVFS builder requires the exact stock EVFS SWFL and `python-lzo`.
It does not read an L3 key, contact a vehicle or perform a flash:

```sh
python3 tools/evfs_patch_builder.py \
  --stock-swfl /path/to/swfl_00002465.bin.130_026_001 \
  --output /path/to/candidate.patched.bin
```

Its output is an independently rebuilt candidate, not the developer's
byte-identical image; it has been validated by offline extraction but not
booted on hardware. Do not flash the daily car.

## Data handling

Do not commit VINs, serial numbers, raw vehicle captures, credentials,
coding/FA/SVT backups, PSdZData, downloaded BMW update archives or extracted
proprietary firmware. Those belong in the ignored `reports/private/` or in a
separate offline analysis workspace. Public write-ups should contain only
sanitised observations, component identifiers and hashes.

SecurityAccess private keys—including `l3_00001ABA.py` and any `l3keys/`
directory—must stay in ignored private storage or outside this repository.
`.gitignore` excludes `l3_*.py` and `/l3keys/` as a backstop, but never rely on
that alone: check the diff before every commit.

The project is unaffiliated with BMW, Magneti Marelli, NVIDIA or the authors of
the third-party research linked from the assessment.
