# EntryNav1 research

Owner-authorised, evidence-led research into the first-generation BMW
`HU_ENTRYNAV` infotainment unit ("EntryNav1") in a 2015 BMW 318d. The goal is to
find a reliable, reversible route to a root shell on the unit, starting with a
spare bench unit rather than the daily car.

> **Current status (2026-12-30):** one developer has demonstrated the leading
> EVFS method on one matching bench unit. This project has verified the software
> inputs offline but has not reproduced the method on hardware. No shell has
> been independently verified by us, and no vehicle writes have been performed.

## Attack vectors at a glance

An "attack vector" here is simply a possible way in. These are research routes,
not ready-to-run exploits. The table is ordered by current priority.

| Route | Plain-English idea | Where it stands | Next step |
|---|---|---|---|
| **EVFS debug-manager patch** | Temporarily patch a small debug program in the early firmware filesystem so the unit starts SSH. Once root is available, write a two-byte `/var` switch, restore the stock program and reboot; debug mode then persists under stock code. | **Primary.** One developer bench unit succeeded with a `CheckMemory` mismatch. Our stock binary, patch, offline rebuild and L3 key have been checked. Our rebuilt image has not been booted. | Bench-test on a spare with a proven stock-EVFS restore path. |
| **HFS+ USB image (CVE-2012-2319)** | Insert a crafted HFS+ filesystem that triggers an old Linux kernel memory bug. | **Strongest known-CVE lead.** The exact vendor kernel may already contain the fix, and no exploit has been built. | Inspect our `hfsplus.ko` and reproduce safely in emulation. |
| **KISU update/recovery** | Trick the update or recovery installer into copying or running an attacker-placed file as root. | **Strong secondary design-flaw lead.** A suspicious staging path exists, but no working update package or trigger is known. | Reverse the exact parser and recovery path on a bench. |
| **DLT and other network services** | Set `TRACE=01` in the head-unit coding to enable diagnostic Ethernet, then inspect old logging and control services. | **Fallback reconnaissance.** We have not measured which services bind. `TRACE=01` does not start SSH, and no remote exploit is proven. | If EVFS stalls, measure what binds and fingerprint DLT on TCP 3490. |
| **Media and image parsing** | Malformed MP3, MP4 or cover art is parsed by old TagLib, GStreamer or image libraries. | **Unverified.** The public EntryNav2 cover-art result has not been shown to apply to EntryNav1. | Identify exact libraries, trigger paths and process privileges; fuzz only in a lab. |
| **Hardware UART / boot ROM / storage access** | Open the module and use debug pins, UART, boot-ROM features or NAND/eMMC access. | **Physical fallback.** No public pinout; the exact SoC and boot-ROM protections still need confirmation. | Identify the board and SoC on a spare; require a full dump and recovery plan. |
| **F028 / L5 debug activation** | Use BMW's official debug-enable workflow. | **Closed for offline owner tools.** It needs online backend authority and an L5 key that is not in the available offline data. | None unless genuine online access is available. |

**These are not entry routes by themselves:**

- The **root password** only helps after a shell or login prompt is reachable.
- **Coding a debug flag in CAFD** does not work; `TRACE=01` enables diagnostic
  mode, not SSH.
- **Re-signing a SWFL** (a modified firmware container) remains an unverified
  claim. No EntryNav1 method is known; the EVFS result works by preserving the
  stock SWE descriptor instead.
- **EntryNav2 or EntryEvo** tools and exploits do not automatically apply to
  this older EntryNav1 unit.

## Research developments

| Date | Development | Why it matters |
|---|---|---|
| 2026-12-29 | **Owner unit baseline recorded.** Read-only ENET identified the head unit and its `130.026.001` software. Eighteen SWFL versions match the developer's unit; one navigation metadata version differs. | We know which exact firmware and hashes to study. See the [owner baseline](docs/owner-unit-baseline.md). |
| 2026-12-29 | **Public leads sorted.** F028 requires online authority; `TRACE=01` only selects hybrid/DLT mode; there is no CAFD debug switch. | Rules out dead ends and avoids repeating already-answered questions. |
| 2026-12-29 | **First EVFS report received.** Screenshots described a modified EVFS producing root SSH. | First concrete EntryNav1 shell claim, but unverified at that point. |
| 2026-12-30 | **Developer evidence checked.** Report, flash/live logs and scripts arrived; all 12 manifest hashes matched. E-Sys was not a prerequisite. The image was written with raw UDS, and SSH survived after the stock manager was restored. | Establishes the current leading method. It is still one developer bench unit, not an independent reproduction. |
| 2026-12-30 | **PSdZData and offline rebuild verified.** The exact stock EVFS and debug-manager hashes matched, and the reported patch reproduces the developer's patched hash. Our rebuilt image extracts the expected patched manager. | The software inputs are checked. Our image's intermediate hashes differ from the developer's, and it has not been booted. |
| 2026-12-30 | **L3 programming key validated.** The owner supplied it privately; it passed the developer client's captured-response self-test and an independent calculation. | Removes the cryptographic blocker. The key is not published, and this is not the L5 debug key. |
| 2026-12-30 | **Public repositories rechecked.** Xander's repository and issue #1 were unchanged. Newer cited work covers emulation, HMI package mapping and CarPlay research. | No new EntryNav1 shell/root vector appeared; the current priorities still hold. |

**Bottom line:** the EVFS route is ready for bench work, not for the road. The
main missing proof is that our rebuilt image boots and that a spare unit can be
safely restored. After that come F15A portability, cold-power persistence, the
optional stock-EVFS reflash and a second-unit reproduction.

## Key terms

| Term | Plain-English meaning |
|---|---|
| **EntryNav1 / EN1** | First-generation BMW `HU_ENTRYNAV` head unit. |
| **Root shell / SSH** | A full administrative command prompt; SSH is the remote login service used to reach it over a network. |
| **EVFS** | An early filesystem partition on the unit that contains boot-time firmware and the debug manager. |
| **SWFL / SWE** | BMW's firmware container format and its signed metadata/descriptor. |
| **HSFZ / UDS** | Diagnostic protocol used over Ethernet to read or flash control units. |
| **L3 key** | Private programming-authentication key used to enter the flashing session. It is not the L5 debug key. |
| **F15A** | A 13-byte fingerprint written during programming. Whether ours can be reused on another unit is unproven. |
| **F028 / L5** | BMW's official debug activation path and the higher-level key needed for it. |
| **CheckMemory** | A flash-time consistency check. In the developer's report, a mismatch did not stop the unit booting. |
| **CAFD** | BMW coding data. Values here control vehicle/head-unit features. |
| **TRACE=01** | A CAFD value that enables diagnostic/logging mode. It does not enable SSH. |
| **KISU** | BMW's software update and recovery framework. |
| **DLT** | A diagnostic logging protocol and daemon. |
| **Bench unit / restore path** | A spare unit plus a proven way to return it to stock if a flash fails. |

## Start here: reading path

### Understand the target

- [Identifying your unit](docs/identifying-your-unit.md) — read the installed
  HWEL, BTLD, CAFD and SWFL inventory with a read-only ENET connection, and
  understand which tools are optional.
- [Attack-vector assessment](docs/attack-vectors.md) — the full reasoning,
  evidence and open questions behind the table above.
- [Owner unit baseline](docs/owner-unit-baseline.md) — the confirmed inventory
  for our car and what the `130.026.001` branch means.

### The active EVFS route

- [EVFS exploit-chain overview](docs/evfs-exploit-chain.md) — a six-stage
  visual and plain-language explanation of the temporary patch and the lasting
  `/var` switch.
- [EVFS debug-patch report assessment](docs/evfs-debug-patch-assessment.md) —
  the original modified-EVFS direct-flash claim, with its evidence gaps and
  safety prerequisites.
- [Developer evidence assessment](docs/evfs-evidence-assessment-2026-12-30.md)
  — what the report, logs and scripts confirm, what they do not, and the
  remaining dependencies for our car.
- [PSdZData verification and offline rebuild](docs/psdzdata-verification-2026-12-30.md)
  — the independently verified EVFS/manager hashes, the rebuilt candidate,
  the L3-key validation and the remaining bench requirements.
- [EVFS reproduction information request](docs/evfs-reproduction-information-request.md)
  — the retained original checklist, now mostly answered. Remaining questions
  are F15A portability, bench reproduction and second-unit confirmation.

### Other routes, plans and records

- [Shell-access assessment](docs/shell-access-assessment.md) — evidence table,
  route scorecard, DLT caveat and the direct-interface test runbook.
- [Experiment register](docs/experiment-register.md) — itemized tests, evidence
  grades, success signals and stop conditions.
- [MINI-EntryNav1-CarPlay assessment](docs/external-carplay-lab-assessment.md)
  — what the public CarPlay lab did and did not demonstrate.
- [130.026.001 artifact request](docs/artifact-request-130.026.001.md) —
  historical request, largely fulfilled by the verified local PSdZData set.
- [Research log](docs/research-log.md) — dated work record and open questions.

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
  evfs-exploit-chain.md       # plus .png and .svg artwork
  evfs-reproduction-information-request.md
  psdzdata-verification-2026-12-30.md
  external-carplay-lab-assessment.md
  artifact-request-130.026.001.md
  research-log.md
tools/
  evfs_patch_builder.py
  hu_direct_probe.py
  render_evfs_chain.py
tests/
  test_hu_direct_probe.py
third_party/
  entrynav1-recon/
reports/
  private/            # live output; Git-ignored except for .gitkeep
```

## Tools

None of the scripts here flashes a unit or writes coding. The EVFS builder only
creates an offline candidate file.

The [EVFS exploit-chain diagram](docs/evfs-exploit-chain.png) is regenerated
with `python3 tools/render_evfs_chain.py` (requires matplotlib).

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

It is intended for the fallback `TRACE=01` test over `192.168.0.2` with a
DUB-E100 or AX88772B adapter in the armrest USB port. It only performs TCP
connects, optional passive banner reads, one well-formed DLT version query and
passive DLT capture. See the assessment's runbook before using it.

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
