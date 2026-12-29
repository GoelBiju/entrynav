# Research log

Dated running record. Conclusions are qualified by branch and by whether they
were measured on-car or derived statically.

## 2026-12-29 — initial assessment, offline evidence and tooling

### Reviewed

- Public EntryNav1 reverse-engineering repository and issue discussion:
  <https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering>
- Merged cross-check of 130.x branch evidence (PR #3).
- KeenLab's "Experimental Security Assessment of BMW Cars" (2018).
- Cai et al., Black Hat USA 2019 BMW paper.
- Magneti Marelli EntryNav RFQ/proposal PDF and the 2017 EN2 declaration of
  conformity supplied by the owner.
- Public BMW software updates `UPD07041`, `UPD07032`, `UPD07044` and
  `UPD07052`, inspected as separate offline copies only.
- `dlt-daemon` v2.18.5 source and its `dlt_buffer_push3`/`dlt_buffer_write_block`
  vulnerability report (<https://github.com/COVESA/dlt-daemon/issues/265>).

### Conclusions recorded

- No public, verified EntryNav1 shell/root exploit was found.
- KeenLab's demonstrated head-unit root chains are against NBT `hu-intel`;
  HU_ENTRYNAV appears only in the test-fleet table, without an EntryNav root
  chain. Claims that KeenLab rooted EntryNav1 over USB are unsupported by the
  supplied paper.
- F028 requires session `0x60` and L5 RSA-1024/e=3 selector-5 signing. Ordinary
  NCD coding is separate. The L5 private key is absent from tested
  PSdZData/E-Sys.
- CAFD `00000DED` byte `0x30040B` is `TRACE`: `01` selects hybrid field mode,
  not debug; no SSH is enabled. `02` behaves as plain field in the reference
  binaries.
- The root DES credential, even when cracked, does not open a route. It must
  match the exact target branch's shadow and needs a login service first.
- `Startusbrecovery` in the public 110.005.010 `earlystarter` would load
  `ehci-hcd.ko` and launch `/usr/bin/sshd -D` if `/dev/sda` exists, but it has
  no call site in that build. It is dormant/unreferenced there, not a stock
  boot trigger. Verify the exact target binary before relying on this.
- The official 110-branch `post_inst.scr` reads named files from
  `/aufs/kisu/install_area/` and copies them into `/bin` and
  `/lib/systemd/system`. This is a concrete privileged staging boundary if an
  attacker can place files there. Reachability on a stock signed unit is
  unknown.
- The public update manifest declares RSA/SHA-256 protection; editing the
  official archive is not a stock attack.
- The 110-branch HMI license includes GENIVI `dlt-daemon`/`dlt-system`.
  CVE-2020-36244 is a heap overflow in daemons before 2.18.6, but the published
  issue describes a connected DLT user/ring-buffer trigger. A one-packet
  unauthenticated TCP trigger was not established; no exploit was sent to the
  car.

### Built

- `tools/hu_direct_probe.py`: direct-HU TCP connect probe, one DLT
  `GET_SOFTWARE_VERSION` query, and passive DLT capture.
- `tests/test_hu_direct_probe.py`: six offline tests, including a mock DLT
  server. All pass.
- `docs/shell-access-assessment.md`: route scorecard and first-car runbook.
- `docs/identifying-your-unit.md`: read-only SVK inventory and tooling guide.

### Open questions

1. Exact owner-unit HWEL/BTLD/CAFD/SWFL versions and I-Step.
2. Whether TRACE=01 plus DUB-E100 actually binds 3490, 3804, 3806, 48925 or any
   other permitted port on the owner's car.
3. Exact `dlt-daemon` version and whether any remotely reachable primitive
   exists in that build.
4. Exact KISU update/recovery binaries: trigger, verification coverage, path
   sanitisation, and who can write `install_area`/`active_area`.
5. Whether the owner's cracked DES credential matches the target shadow.
6. Exact SoC generation of the owner unit and whether accessible Tegra UART or
   recovery test points exist.

### Next

1. Read the SVK with the ENET cable.
2. Obtain matching PSdZData Full containers.
3. Run the direct-HU baseline probe after coding/readback of `TRACE=01` and a
   reboot, if the owner chooses to make that coding change.
