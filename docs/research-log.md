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

## 2026-12-29 — attack-vector triage

### New evidence

- Compared upstream Linux `v3.1.10` HFS+ code with the fix for CVE-2012-2319.
  The vulnerable copies in `hfsplus_readdir()` and `hfsplus_rename_cat()` copy
  an on-disk catalog record using an unchecked `entrylength` into a fixed-size
  stack object. The bounds checks added by upstream commit
  `6f24f892871acc47b40dd594c63606a17c714f77` are absent from v3.1.10.
- EntryNav reports kernel `3.1.10-WR3.0.2ax` in inspected 130.x material. It is
  in the affected upstream lineage, but Wind River may have backported the fix;
  the exact APPKERN still needs checking.
- The 2018 HFS+ workqueue use-after-free fixed by commit
  `66072c29328717072fd84aaff3e070e3f008ba77` relies on `sbi->sync_work`, which
  is not present in the vanilla 3.1 HFS+ driver. Do not conflate a white-screen
  workqueue test with that specific bug without logs or a binary diff.
- The official 110-branch update contains TagLib and Tracker MP3 extraction
  code, and `vmostMMP` has `extractTaglibMetadata` references. GStreamer 0.10
  plugins are also present. This is a broad userspace parser surface, but no
  specific exploitable bug has been identified yet.
- Reviewed the DLT ring-buffer issue again. CVE-2020-36244 is real in old
  daemons, but the published trigger description concerns a connected DLT
  producer/ring-buffer state. An unauthenticated TCP one-packet trigger is not
  established.

### Updated priorities

1. HFS+ CVE-2012-2319 is now the strongest **known-CVE** candidate, conditional
   on the vendor kernel lacking the bounds checks and an automatic mount/list
   path existing.
2. KISU staging/recovery remains the strongest **design-flaw** candidate.
3. DLT is primarily information disclosure/recon until the live bind test and a
   local replica show otherwise.
4. MP3/MP4/TagLib/GStreamer is a fuzzing programme, not yet a named exploit.
5. UART/RCM remains the hardware fallback.

The detailed reasoning and discriminating experiments are recorded in
[attack-vectors.md](attack-vectors.md).

## 2026-12-29 — experiment register and private correspondence

- Received private field-test correspondence under non-public sharing terms.
  Its detailed claims, branch-specific addresses, image hashes and raw-log
  references are intentionally excluded from this public repository.
- The material motivated a safer experiment register with explicit evidence
  grades, gate-zero inventory work, HFS+ static/runtime tests, network and KISU
  tracks, proof criteria and stop conditions.
- The white-screen observation remains non-diagnostic without service/kernel
  logs. HFS+ must be established from the actual driver code and controlled
  experiments, not inferred from a UI symptom.
- No private claim is recorded here as verified. Independent findings remain:
  upstream Linux v3.1.10 lacks the CVE-2012-2319 bounds checks in the relevant
  HFS+ paths, public EntryNav SGBD lists KISU signature/hash failures, and our
  public-update inspection found the `post_inst.scr` staging logic.

## 2026-12-29 — debug-manager access without an L5 signature

- Reframed the debug objective: F028 is one entry point to the capability, not
  the only possible route. Candidate alternatives are another caller of
  `debug_mode_manager start`, an indirect systemd/D-Bus/`vmostcdcfb` path, a
  setuid contract that permits some unprivileged local caller, or any write
  primitive that can set `/var/opt/firewall/switch` to a debug value.
- Added Track D to [experiment-register.md](experiment-register.md), with
  static call-site, orphan-unit, setuid, switch-semantics, alternative-job and
  already-root convergence tests.
- No gate-free F028 path is known. The key discriminator is whether a
  non-F028 trigger exists in the exact rootfs; this is now a firmware
  reverse-engineering priority rather than a reason to retry F028.

## 2026-12-29 — EntryNav2/ZGW repository assessment

- Reviewed `elsi06/entrynav2-zgw-research` at commit `bf5124c`. Its `zgw_lab.py`
  is explicitly a synthetic TCP forwarder on loopback, not real ZGW firmware.
  `hu_ssh.py` reads DIDs F101/172A over HSFZ or checks an explicit SSH banner;
  it does not enable SSH. The MINI EntryEvo mount observations are from a
  different head unit. None of this establishes a transferable ZGW/gateway
  bypass for EN1.
- The substantive lead is a separate EntryNav2 lab report: crafted PNG cover
  art in an MP3 reached the original EN2 HMI image decoder and yielded root
  code execution in 5/7 QEMU runs, with virtual-network root SSH after a
  temporary firewall exception. It was not demonstrated on a vehicle, used a
  replacement kernel/shims and manual processes, and publishes no crafted
  images, generator, payload or root-cause CVE. Treat as an unverified lab
  lead.
- EN1 does have an analogous album-art surface: public 110-branch `vmostMMP`
  strings show cover-art extraction/selection/raw-data classes; Tracker's MP3
  extractor has APIC/album code; public 130.x HMI analysis shows `HmiMain3D`
  links `libDevIL`. Added cover-art path mapping and decoder testing to Track M.
- Added optional read-only DID `0x172A` check; it is only diagnostic recon and
  its IP layout is unverified for EntryEvo and EN1.

### Adjacent media and peripheral targets

- FLIC is treated as exhausted unless new crash evidence appears; negative
  results are parser-specific and do not cover other shared components.
- Prioritized adjacent targets: HMI image decoder reached by cover art, the
  TagLib/Tracker metadata-to-UI path, and privileged `ceconn` USB plugins
  parsing a malicious MTP/accessory peripheral.
- Added coverage reconciliation, metadata-path, malicious-USB and exact
  GStreamer plugin inventory tasks to Track M. No new EN1 vulnerability is
  claimed.

## 2026-12-29 — owner's pre-ENET navigation readout

Owner reports the navigation software-information screen shows:

```text
Europa
BMW Group
101143.3.412
Road Map EUROPE Route
2015-2A
RL_EntryNav_Nav_I16293A
```

This identifies a navigation-capable EntryNav1 using the Route map family.
`101143.3.412` is the 2015-2A map-data part; `RL_EntryNav_Nav_I16293A` is a
navigation application/build identifier that appears on multiple public
EntryNav1 navigation units and map releases. The same string is reported on a
public F30 navigation unit with BTLD 130.020.001, on 130.026.001 units and on
other 2015-era cars, so it does not establish our HWEL, BTLD, CAFD or I-Step.

The factory-era map does not prove the head unit firmware was never updated.
ENET F101/SVK remains the first branch-determining measurement; the screen is
useful only to confirm the navigation variant and that the unit is powered and
operational.

## 2026-12-29 — community sync and the two-transport USB chain

### New information incorporated

- Re-read issue #1 through the latest available comments. No reply from the
  USB-stick claimant or newer bind-test result was present at this checkpoint.
- The latest issue corrections match the repository: F028 is session `0x60` +
  L5; TRACE=01 is hybrid rather than debug; the `fw-debug-mode` unit is an
  orphan; the root hash is solved; production 130.x evidence points to T20;
  SWFL containers are readable offline.
- A collaborator's USB exploit notes describe payload delivery through the
  official update path from a FAT USB mass-storage stick, using a modified
  container described as "SWPC"/`updXXXXX.bin`-style. The DUB-E100 is used only
  after that payload enables `sshd`, as the network link to reach SSH. It is not
  itself an update-parser entry path.
- Public `entrynav.prg` documentation uses SWUP/SWIP terminology and reports
  separate errors for SWIP signature failure, SWUP hash failure and SWUP
  signature failure. There is no `SWPC` token in that public SGBD text, so the
  claimed container name/layout still needs to be obtained and verified.
- The same SGBD lists pre/post-install script errors and recovery actions
  (restart, clear KISU updates, reset to last I-Step, clear persistence,
  activate subsystem mode). This supports treating update, recovery and
  post-install staging as distinct trust-boundary paths.

### Assessment update

- Attack-vectors document now distinguishes the **USB update delivery
  transport** from the **post-exploitation USB-Ethernet network transport**.
- A modified container on a stock signed unit still has to explain how the
  SWIP signature, SWUP hash and SWUP signature gates are passed or bypassed.
  An emulator/UI-hook demonstration does not establish that.
- No change to the HFS+ vs KISU priority: HFS+ CVE-2012-2319 remains the
  strongest known-CVE candidate, pending exact APPKERN verification; modified
  USB packaging remains the highest-payoff design-flaw/unverified-claim lead.

## 2026-12-29 — public progress update and NBT Evo comparison

### New public 130.x static findings (issue #1 comment 8183720256 / README head)

- **FIS** is reported as an integrity detector, not an execution/boot gate;
  mismatch can yield a DTC. It does not cover `kisuswagnt` or the KISU config.
- **KISU normal path** verifies SWUP hash/signature before extraction.
  A second **control-command path** is reported to extract with no visible
  signature-verify call and unsafe libarchive/path handling into
  `/tmp/kisu/control_command_chk/`. This is a concrete path-traversal hypothesis,
  observed statically only and not tested. Added K-09 through K-12.
- **`SIGNVERIFYOPTION`** mode 2 is documented in a BMW comment as bypassing
  SWUP signature verification, but the config is read-only and read once at
  startup; flipping it needs an existing write primitive/NAND access.
- **Hybrid firewall** is now described as opening DLT/UDS plus the root speech
  data port on both `eth0` and `usbDLink0`; SSH 22 stays closed. This revises
  earlier emphasis on `usbDLink0` only. Must be measured on-car; added N-08.
- **Speech service** details: root UID, DAC-override/ptrace caps, DSI through
  servicebroker TCP 3746, exposed data port 48925. Reported single `system()`
  is a `cp -f` backup routine; attacker control of its arguments is unproven.

### NBT Evo repository assessment

- `vandelayautollc/nbt-evo-reversing` at `e967503` targets NBT Evo 007.xxx
  (`BTLD 00001FFD`), not EntryNav1. Its debug-enable script uses NBT-Evo-specific
  HSFZ/UDS flashing, an owner-local L3 key and unsigned WOODOO file-copy
  containers to modify `/fs/sda0/opt/sys/etc/starter.cfg` (`OPT_DEBUG`) live.
  None of those formats, paths, keys or binaries applies to EN1, and brick risk
  is high. The repository says it is mostly superseded by nbt-evo-toolkit.
- Its FSC public-key replacement method allows self-signed FSC feature/map codes
  only after overwriting the on-device verification modulus, which the README
  does over SSH after debug access. It is not an initial foothold and does not
  replace firmware-update signing keys.
- Only the concept transfers: one config change can enable debug. EN1's
  equivalent is `/var/opt/firewall/switch` / `debug_mode_manager`, which needs
  a root write or existing root/helper primitive; the KISU control-command
  extraction path is a more relevant EN1-specific lead than porting NBT Evo.

## 2026-12-29 — anecdotal ASIX/read-only claim

- Received an unverified secondhand report that TRACE=01 recognises the USB
  Ethernet adapter but fails to activate it because an ASIX file must be
  renamed on a read-only partition, making USB SSH impossible.
- Current public disassembly contradicts a universal blocker: hybrid sets ASIX
  from TRACE=01; debug forces ASIX true independently and starts sshd. TRACE=01
  alone is not a precondition for SSH—it does not enable SSH at all. udev
  interface naming is not a filesystem rename.
- Recorded as an unverified branch-specific possibility. Added experiments to
  verify adapter VID:PID, extract exact rootfs, inspect
  `96-ethDLink.rules`/`startNET.sh`/`set_kmodule_asix`, and measure link/ARP
  and listeners live. No claim of impossibility should be published without
  that evidence.

## 2026-12-29 — why not patch F028 or enable sshd at boot

- The L5 gate is not the only obstacle to modifying F028. The verifier may live
  in the gateway/BTLD/diagnostic component rather than only the Linux rootfs;
  changing `sshd.service` or `debug_mode_manager` would not remove an upstream
  check.
- Normal software installation passes KISU SWIP/SWUP signature and hash checks
  before the files become active. FIS being only a detector says file-level
  integrity does not block execution after a write, but it does not provide a
  write primitive or bypass update signing. Boot-chain verification, read-only
  UBIFS/overlay behaviour and dm-verity remain to be checked in exact firmware.
- Patching F028 is therefore at least as hard as obtaining root write/execute,
  and once that capability exists it is unnecessary: invoke
  `debug_mode_manager start` at runtime, or with a root file-write primitive
  set the debug switch and reboot. Enabling `sshd.service` at boot is an
  alternative but more invasive and offers no advantage over the debug switch.
- Added D-11 through D-13 to the experiment register.

## 2026-12-29 — on-car ENET read: branch confirmed as 130.026.001

- USB-C Ethernet adapter enumerated on the Mac as `AX88179B` (`en14`), link up
  at 100baseTX full duplex with self-assigned `169.254.115.1/16`.
- Read-only HSFZ discovery found the ENET gateway on a `169.254.x.x:6801`
  link-local address (redacted).
  No DoIP. The head unit answered UDS address `0x63`.
- F101 SVK decoded 24 records. HWEL `00001703` `004.002.001`; BTLD
  `00001ABA` `130.026.001`; CAFD `00000DED` `003.015.041`; FLSL `0000246E`,
  IBAD `0000246A`, 0000246D/2465/2466 and the SWFL set all at `130.026.001`.
- This matches the public 130.026.001 reference branch, so the newer FIS/KISU/
  debug-mode-manager/firewall static analysis is directly branch-relevant.
  It does **not** match the private 130.008.003 HFS+ exploit report; those
  addresses/images cannot be used. A 130.026.001 kernel chain needs its own
  extracted vmlinux/module and symbol work.
- Supported identifiers were sparse and matched published EntryNav1 behaviour;
  SecurityAccess 27 01 returned 0x7F. No coding/write/routine/key attempt was
  made.
- Raw F101 output includes VIN/serial and remains in ignored reports/private/.
  Only the sanitized baseline is tracked in docs/owner-unit-baseline.md.

## 2026-12-29 — MINI-EntryNav1-CarPlay public lab reviewed

- Reviewed `mathisverleye02-arch/MINI-EntryNav1-CarPlay` at its single public
  commit `bf2d173`. Its own README says paused prototype, no working CarPlay
  projection, no installation package.
- Real observation: a Mac-side iAP2/CarKit lab reached `1D00/1D01/1D02` and the
  iPhone requested a certificate (`AA00`), then stopped. No MFi certificate,
  authenticated session or projection followed. The stock MINI/iPhone test was
  ordinary USB audio/metadata/artwork, not CarPlay.
- Synthetic video/RTSP and ARM tests are lab-only; there is no complete AirPlay
  receiver and no physical head-unit execution route.
- Target reference is a 2017 MINI HWEL `000019F7` `004.003.003`; our car is
  HWEL `00001703` with software at 130.026.001. Results do not establish
  compatibility with our unit.
- For an Android-only owner this does not unlock Android Auto; for the shell
  goal it provides no code execution. It modestly corroborates that normal USB
  media reaches the HMI artwork path, already part of the cover-art lead.
- Detailed assessment: [external-carplay-lab-assessment.md](external-carplay-lab-assessment.md).

## 2026-12-29 — PSdZData Full unavailable locally

- The owner does not currently have PSdZData Full. No matching EVFS/AFS/APPKERN
  binary set is present on the Mac; public UPD07041/07052 fragments are
  insufficient.
- Unofficial mirrors and leaked/unauthorised access are out of scope. Options
  are authorised BMW AOS/workshop programming data, a private extract from an
  owner who already has the matching PSdZData, or an authorised dump from an
  equivalent unit.
- Prepared [artifact-request-130.026.001.md](artifact-request-130.026.001.md)
  with the minimum files needed, preserving private terms and excluding VINs,
  credentials, keys and raw vehicle dumps.
- PSdZData selection clarified: the requirement is not a label matching the
  old factory I-Step but a Full release containing EVFS 2465, AFS 2466, APPKERN
  246D (and optionally 225E) at SWFL `130.026.001`. Public documentation
  directly demonstrates those four packages in **4.55.11 Full**; the
  cross-check reference set was 4.63.11, and Xander extracted full 4.63.22.
  4.55.11 Full is the strongest minimum known-good choice; newer releases must
  be checked for exact package membership before use.
- Exact PSdZData SWFL naming confirmed from public checking code:
  `swfl_<id>.bin.130_026_001` and `swfl_<id>.xml.130_026_001`.
  Core minimum six files: 0000246D, 00002466 and 00002465 payload+metadata.
  Optional HMI set: 0000225E (HmiMain3D/libs), then 0000225F and 0000245B.

## 2026-12-29 — Re-check after reported SWFL-mod SSH claim

- Re-fetched Xander's repository (`8aafe66`, unchanged) and issue #1 (44 public
  comments, newest at 21:45 UTC). No commit or comment demonstrated SSH on a
  first-generation EntryNav1. The repository still states no shell/code
  execution, and the only first-generation EN1 network scans recorded remain
  fully filtered.
- The closest new statement is a commenter's assertion that commercial BMW
  tools modify and sign SWFL/BTLD/SWFK using SWE Creator and a signing key
  stored in E-Sys. No modified package, hash, flash log or SSH transcript was
  provided and the key identity was disputed. A root password was posted in the
  same thread, but no service was shown accepting it.
- Re-signing modified SWFL is a distinct firmware supply-chain route, not the
  F028/L5 SecurityAccess gate. With a valid signing capability and flash route
  it could enable `sshd` in the rootfs directly; without the private key or a
  verifier flaw it is not an owner-available path. The L3/L4 coding key is not
  established as a package-signing key.
- Commercial EN2/EntryEvo/NBT EVO SSH and SWFL tooling is not transferable.
  `kdrcoding` explicitly excludes original EntryNav1. No claim was found that
  demonstrates first-generation EN1 support.
- Recorded the lead as unverified with required proof in
  [attack-vectors.md](attack-vectors.md) and added Track S to the register.

## 2026-12-29 — Private report: modified EVFS direct flash → EN1 root SSH

- The owner supplied a photograph of an AI-assisted bench-session summary.
  It is a second-hand report, not raw logs. The exact metrics/patches are kept
  in ignored `reports/private/evfs-debug-patch-report-2026-12-29.md`; the
  original screenshot is stored there too. The source report's sharing terms
  have not been clarified, so only a sanitized assessment is in public docs.
- Claimed chain: patch `check_debug_mode()` in EVFS `00002465`
  `debug_mode_manager-3.9.0` to return zero (debug), rebuild the LZO/UBIFS node
  and CRC, UBI and LZMA SWFL, preserve the stock 396-byte SWE descriptor, flash
  EVFS over UDS using a captured E-Sys recipe, and reboot. The report observed
  `SSH-2.0-OpenSSH_5.2`, a root login with `uid=0(root)`, kernel
  `3.1.10-WR3.0.2ax_standard`, `armv7l`, `TEGRA_R19064A`, DLT on 3490, and
  persistence across reboots. The current HU IP was read with DID `0x172A`.
- The reported ARM bytes decode to `mov r0,#0; bx lr` over a valid prologue.
  The reported check-debug arithmetic (`617*k + 541`, equivalently
  `value mod 617 == 541`) matches independent public analysis, as do the
  debug branch's SSH/firewall helpers. This makes the report technically
  plausible, but it does not replace raw evidence.
- Reported `CheckMemory` result was a positive UDS response with a mismatch
  status, yet the unit booted with the stock SWE descriptor. If true, this is
  a direct-flash trust-boundary issue, not a BMW SWE signing-key exercise and
  not the earlier SWE Creator claim. The unsolved gate is how programming
  session/erase-write authorization was obtained and the exact UDS recipe.
- Reported debug firewall allows TCP 22 on `eth0` via `debug-input-hsfz` as
  well as `usbDLink0`. If confirmed on our build, SSH after the patch should no
  longer require TRACE=01 or a DUB-E100.
- Not established: the reporter's HWEL/BTLD/CAFD/SWFL versions, whether the
  unit was stock, raw flash/SSH logs, hashes, signature enforcement details,
  FIS/DTC results or a tested restore. The exact offset must not be reused on
  our 130.026.001 EVFS without extracting and checking the binary.
- If accurate this is now the leading route and bypasses F028/L5, HFS+,
  KISU and the dongle for initial access. It requires a spare unit and a
  verified restore; it must not be tried on the daily car first.
- EN2/EntryEvo is not covered. Its debug/SSH gate and verification model differ
  and public EN2 work reports per-SWE hash checking. Do not transfer the patch.
- Recorded the sanitized assessment in
  [evfs-debug-patch-assessment.md](evfs-debug-patch-assessment.md), added
  Track F to the register, and updated the route assessments. Exact patch
  bytes and addresses remain out of the public repository at this stage.

## 2026-12-29 — Follow-up: reported stable stock-manager + switch persistence

- A second private screenshot reports the stable phase. From the patched-EVFS
  root boot the reporter wrote `/var/opt/firewall/switch` as two raw bytes
  `04 86`, restored the original 29,052-byte `/bin/debug_mode_manager-3.9.0`
  (`cmp` equal; setuid-root mode preserved), rebooted, and obtained root SSH
  again under the stock binary. Reported uptime advanced from 64.59 s to
  110.85 s on the same boot with no reboot loop.
- `0x0486` = 1158 = 617·1 + 541 and `1158 mod 617 = 541 = 0x21D`, matching the
  independently documented debug-switch arithmetic. This is strong
  corroboration of the reported semantics, though still not a raw capture.
- The reporter describes FIS as untouched and valid because the manager binary
  is original and the only intentional persistent difference is the `/var`
  switch. This needs one careful distinction: FIS file integrity may be clean
  while the flashed EVFS SWE container/CheckMemory value still differs. Those
  are separate layers; the latter may matter for future programming/dealer
  updates even if boot is unaffected.
- Remaining checks: exact `/var` mount/ownership/mode and raw-byte parser,
  persistence across a full power loss/Bus Ruhe rather than only warm reboot,
  whether an update clears `/var`, whether stock-EVFS reflash can remove the
  SWE mismatch while retaining the switch, and raw post-reboot evidence. The
  initial modified-EVFS flash and its programming-session authorization remain
  the prerequisite gate.
- Security note: the stable state keeps a debug firewall, legacy OpenSSH 5.2
  and a known root credential. This is a bench-only configuration; rotate the
  credential and restrict the interface if it is kept, then revert debug mode.
- Updated the public assessment, README, attack vectors, route scorecard,
  artifact request and Track F (F-15 through F-19). Both screenshots and exact
  details remain in ignored `reports/private/`.

## 2026-12-29 — Developer clarification: E-Sys flash first because SWFL versions must match

- The developer reports that the EVFS patch trick is only manageable if the car
  is first flashed with E-Sys and then patched, because the SWFL versions need
  to be the same.
- The exact requirement is unresolved: E-Sys may have been used to align the
  installed SWFL/AFS/APPKERN/I-Step set to the patch source, to establish the
  programming session/SecurityAccess reused by the custom writer, to write the
  patched image itself, or a combination. The earlier report described a
  captured raw-UDS EVFS write, so the division of labour needs to be stated
  explicitly rather than inferred.
- Our car already reports HWEL `00001703` `004.002.001`, BTLD `00001ABA`
  `130.026.001`, CAFD `00000DED` `003.015.041`, with EVFS `00002465`, AFS
  `00002466` and APPKERN `0000246D` at `130.026.001`. The critical question is
  whether any E-Sys flash is required when the installed EVFS version already
  matches the patch-source container. If E-Sys was needed for version
  alignment, our car may already satisfy it; if it supplied authorisation, we
  still lack that path. We must not assume a full-vehicle I-Step update is
  needed or safe.
- The developer's PSdZData/E-Sys versions, target I-Step, pre/post SVK/SVT,
  affected module set, raw logs and the exact E-Sys-to-patched-write handoff
  are now the highest-priority missing data. A structured request was added at
  [evfs-reproduction-information-request.md](evfs-reproduction-information-request.md)
  and linked from the assessments and artifact request.
- Added F-20 (resolve the E-Sys-first requirement) and F-21 (bound the E-Sys
  flash scope) to the register. Do not run any E-Sys flash on the car until the
  target I-Step and module set are known.

## 2026-12-30 — Developer report and evidence pack received

- Received a sanitized report plus a 13-file, 42 KB archive. The archive ZIP
  SHA-256 is `67cdee4c...`; all 12 files in its SHA256SUMS manifest matched,
  and both archive/standalone copies of REPORT.md hashed to
  `61a00d08740cc783af1fa0b50e088abec7c041bba80ba711bc76012f2826e446`. The pack
  contains logs, scripts and hashes, not firmware or L3 keys. Raw files remain
  private because they contain IPs, a host-key fingerprint and developer paths.
- **E-Sys question resolved:** E-Sys was not a version-alignment or
  programming-authorisation prerequisite. The successful bench unit already
  had the exact 130.026.001 inventory. E-Sys was used to observe the EVFS PDU
  sequence and later to repair CAFD/SVK after earlier manual experiments; it
  removed four old TYPE_C0 entries. The patched EVFS was written by a custom
  raw-HSFZ/UDS client using Programming session 02 and L3 SecurityAccess from
  BTLD `00001ABA`, with an E-Sys-generated 13-byte F15A fingerprint.
- The raw flash log confirms: initial `10 02` refused (0x22), coding-session L3
  auth did not open programming, E-Sys-style PrepareVehicleForFlash
  preconditions were applied, `10 02` accepted, programming-session `27 11/12`
  L3 accepted, F15A accepted, EVFS erase accepted, and three download segments
  (8-byte header, 30,223,318-byte LZMA stream, 396-byte descriptor) sent. The
  LZMA transfer took 1,244.7 s in the log (report rounds to about 1,238 s).
  CheckMemory returned `71 01 02 02 01`; reset followed.
- Stable phase confirmed by live-state log: `/var/opt/firewall/switch` is two
  raw bytes `04 86`, mode 0644 root:root on a separate `/dev/mmcblk0p1` ext4
  `/var` mount; original `debug_mode_manager` was restored byte-for-byte with
  mode `-rwsr-x--- root udsdiag`; FIS was reported clean; SSH persisted across
  reboots and later E-Sys coding. CheckMemory was not re-run after the in-place
  file restore; the EVFS container remains the patched image.
- Our car's relevant inventory matches the developer's 24-entry base state:
  HWEL/BTLD/CAFD/EVFS/AFS/APPKERN and all 18 SWFL versions match. Our
  `00001DDF` metadata is `255.003.002` vs their `255.001.139`; our car already
  has no extra TYPE_C0 records.
- Remaining technical dependencies: the BTLD `00001ABA` L3 key (the archive
  omits it; must be derived from our own PSdZData and validated against the
  captured self-test), exact stock EVFS SWFL hash match to `6ED2...`, original
  manager hash match to `85D9...`, F15A cross-unit portability, a spare bench
  and restore path, and optional tests for cold power loss and a stock-EVFS
  reflash retaining the switch.
- F15A analysis: our own raw F101 SVK contains the same 13-byte field with a
  different, older leading value (2019-like vs their 2026-like), implying a
  programming-event fingerprint rather than a VIN blob; cross-unit reuse still
  needs a bench check.
- Evidence quality caveats: E-Sys scope summary says 13 SWFLs while the report
  says 18; the E-Sys log excerpt covers only 17:07:06–17:08:59 and one visible
  SWE load. On-device `od` and `sha256sum` were missing, so those checks failed;
  content equality is recorded via `cmp`, and hashes are host-side. No second
  unit or independent reproduction is provided.
- Added [evfs-evidence-assessment-2026-12-30.md](evfs-evidence-assessment-2026-12-30.md),
  updated README/attack vectors/shell assessment/artifact request/baseline,
  added F-22 through F-27 to the register, and marked F-01/F-02/F-03/F-18/F-20/
  F-21 as answered/complete. Raw evidence and verification notes are stored
  under ignored `reports/private/entrynav1-20261230-evidence/`.

## 2026-12-30 — PSdZData v4.63.11 verified; EVFS rebuilt offline; L3 tooling blocked

- The owner supplied `F30-EntryNav1-PSdZData-v4.63.11` in Downloads. It is a
  selective F30 EntryNav1 subset (SWEs plus security), not a global full tree,
  but it contains the required EVFS/BTLD/security files.
- `swfl_00002465.bin.130_026_001` (30,223,722 bytes) hashes to
  `6ED24C4891B730DE4E983C248D303C4372E6995E2AFB43524F2F000CAE233EB7`, exactly
  the developer's stock EVFS. Decoding its 8-byte wrapper, 30,223,318-byte
  LZMA stream and 396-byte descriptor gives a 48,758,784-byte UBI
  (`ea4edd70…`). UBI volume `ev_fs` has 370 data LEBs.
- UBIFS extraction gave `/bin/debug_mode_manager-3.9.0`: 29,052 bytes,
  SHA-256 `85D94A165FA624A454A3DE3E322C904BA3724E4CFBA3A977825C4035BA609FC4`.
  The FIS database record confirms uid 0, gid 2002, octal mode 104750
  (`-rwsr-x---`) and stores the file's MD5
  `4bf630dede9ac52c48c01191f41ec398`, which matches. The relevant software
  baseline matches the developer and our F101 inventory (apart from the known
  navigation-metadata difference).
- The reported check_debug_mode bytes are at file offset 0x2C20; replacing
  them with `mov r0,#0; bx lr` gives patched-manager SHA-256
  `0ED3D47B0B122EC6F271D3D07132130D5F6BB914BC630BCD943B6FC14B33A8C0`,
  exactly the developer's patched-manager hash. These stock/patch matches are
  independently confirmed.
- Offline rebuild located the target UBIFS node at logical 45,847,048
  (LEB 361, intra-LEB 8,712), physical PEB 363, UBI node file offset 47,591,944.
  After correcting the UBIFS header length field (offset 16, not 12), a
  level-9 LZO recompress (`python-lzo`) gave 1,998 bytes, node length 2,046,
  recomputed CRC; ubireader extracts the exact patched manager from the result.
  Our patched UBI/UBIFS hashes (4f10…/8063…) differ from the developer's
  reported intermediate hashes (7c9b…/e473…); the cause is unresolved, and the
  independently rebuilt image is a bench candidate rather than byte-identical.
- An LZMA-alone wrapper was built with the original properties/dictionary and
  known uncompressed size, padded by 472 zero bytes in the fixed slot; streaming
  decompression reaches EOF and returns exactly the patched UBI. The candidate
  SWFL has the original 30,223,722-byte size, SHA-256
  `7CB624DB985A0416E5E2F663893EF8DF793BEDA9BE0B4366E5415F1980C6BAD9`; it differs
  from the developer's reported patched-SWFL hash (A44B…). It has not been
  booted on hardware.
- Added [psdzdata-verification-2026-12-30.md](psdzdata-verification-2026-12-30.md)
  and our own offline builder
  [tools/evfs_patch_builder.py](../tools/evfs_patch_builder.py). The builder
  verifies the exact stock image, patches the node with the correct header
  layout and prints expected patched-manager hash; it never contacts a car.
- **L3 blocker:** the security files include the BTLD `00001aba` L3 entry, but
  the public L3 extractor additionally requires `bmw_logo.png` and
  `bmw_mini_logo.png` from E-Sys `resource.jar`. No such images/resource.jar
  exist in this PSdZData subset or elsewhere found on the machine; the developer
  archive omitted the derived `l3_00001ABA.py`. Thus the L3 programming key
  cannot yet be derived. It is not the L5 key and must remain private.
- Updated README/register/artifact request/evidence assessment. The immediate
  next inputs are the E-Sys logo resources (or a privately supplied derived L3
  key) and a spare bench unit; do not flash the daily car.

## 2026-12-30 — L3 key supplied privately and validated

- The owner supplied the already-derived BTLD `00001ABA` L3 key
  (`l3_00001ABA.py`) privately. It is stored only under ignored
  `reports/private/entrynav1-20261230-evidence/l3keys/` with restricted
  permissions (directory 0700, file 0600). It is not copied into public docs,
  this repository, or the archive and must not be posted.
- The developer client's captured-response self-test reports
  `BTLD 00001ABA L3 key / signature self-test: OK` with a 1024-bit modulus,
  `e=3` and `L3_MODLEN=128`. An independent calculation reproduced the exact
  captured signature-word SHA-256
  `ae7fa79c8c5e2f6825ab3642011388999c4fc4b557d2bb21c99b63f9d9870766`
  for the recorded test seed. The RSA verification round-trip succeeds.
- This resolves the cryptographic blocker. The E-Sys logo images would only be
  needed to derive the key from scratch; the supplied key makes that
  unnecessary. The key is the programming-level L3 key, not L5.
- Updated the public status in README, the PSdZData verification document,
  evidence assessment, attack-vector recommendations, shell-access assessment,
  experiment register (F-22 complete) and artifact request. All offline
  cryptographic inputs for the EVFS patch route are now available.
- Remaining work: adapt/review the raw HSFZ/UDS client for our Mac and bench,
  verify F15A portability, bench-test the independently rebuilt EVFS candidate,
  keep the EVFS-restore path, and test cold-power persistence/optional stock
  EVFS reflash. No vehicle writes were performed. Do not flash the daily car.

## 2026-12-30 — Attack-vector and knowledge currency audit

- Rechecked the [Xander EntryNav1 repository](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering)
  and [issue #1](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1).
  The repository remains at `8aafe66`; issue #1 still has 44 comments, with the
  latest at 2026-12-29T21:45:04Z. No new public EntryNav1 root or shell result
  appeared, and no statement changes the EVFS assessment.
- Rechecked the other public repositories cited in these documents. The
  [MINI CarPlay lab](https://github.com/mathisverleye02-arch/MINI-EntryNav1-CarPlay)
  remains a paused lab that stops at the Apple authentication certificate
  request. [EntryNavLab](https://github.com/salihsavuran/EntryNavLab) and the
  [entrynav1-carplay](https://github.com/mahmoodali-01/entrynav1-carplay) issues
  added emulator, HMI package-mapping and synthetic runtime work, not a way to
  execute code on a stock head unit. The reviewed [l3-extractor-gui](https://github.com/anauv/l3-extractor-gui)
  remains at `1a07a07`. None changes our route priorities or adds a new
  actionable vulnerability.
- Reconciled stale status language across README, the shell and attack-vector
  assessments, the CarPlay lab conclusion, the experiment register, the
  identifying guide, the artifact request and both EVFS assessments. The EVFS
  bench test is now consistently the primary stage; HFS+/CVE-2012-2319,
  KISU/recovery, DLT/speech, media parsers and hardware access are secondary
  tracks. KISU is the strongest **non-EVFS** design-flaw lead, not the leading
  route overall.
- In the experiment register, the private developer evidence is upgraded from
  an unsupported field report to manifest-verified logs/scripts plus hashes,
  while still not counting as independent reproduction. G-03 is recorded as
  partially complete for the EVFS route (EVFS/security verified; APPKERN/HMI
  extraction not complete), F-06's offline rebuild is complete, and the final
  strategy starts from the EVFS bench test rather than gate-zero inventory.
- Still open before any daily-car action: adapt the raw-UDS client, verify our
  candidate on a restorable bench, resolve the intermediate-hash difference,
  test F15A portability, prove cold-power persistence, test the optional
  stock-EVFS reflash, and obtain a second-unit reproduction. No vehicle writes
  were performed during this audit.

## 2026-12-30 — Second-car handoff; image builder corrected; coding/display findings

- Received a private developer handoff for a second F31 316d at
  `130.026.001`. The archive, English companion and sources companion were
  extracted only under ignored `reports/private/`. The archive manifest
  matched **77/77** files and the package manifest **69/69**; the companion
  documents matched the archive copies. The package includes private keys, a
  root credential, VIN and vehicle-specific coding and must not be published.
- The report describes a successful EVFS flash using the car's own F15A read
  from F101: 7,403 blocks in 1,546.8 s, CheckMemory mismatch, reset, temporary
  root SSH, finalize to stock manager plus switch `04 86`, and a later reboot
  with SSH active. It says the stock recovery path was prepared but not run.
  Raw flash/live logs are referenced in the package but were not included.
- **Dark display explained:** residual flash and CommunicationControl state
  (`28 01 01`) left the HMI running while the display/backlight stayed off.
  Clearing flash mode, `28 00`, `85 01` and returning to Default restored the
  display immediately. The updated client performs this cleanup automatically.
- **Coding/SVK overwritten:** the raw EVFS write replaced vehicle-specific
  `/coding` and damaged the SVK (CAFD missing, NCD signature invalid). Restoring
  the car's own NCD/CPS backup and six `/coding` files from NCD groups brought
  back the full iDrive menu. Generic factory coding is not a substitute. The
  F101 `SWFL_00002465` entry still shows a `TYPE_46` placeholder and needs
  E-Sys/SVKManager or equivalent repair.
- **Builder correction:** the handoff's hardware-tested SWFL is
  `2e575f98…eaf2` (patched UBI `4ca5737b…89bc`). Our previous builder omitted
  the active TNC index-branch length/CRC update and used Python's
  EOS-emitting LZMA path; its `7cb624db…` candidate is superseded. A private
  local rebuild with the handoff algorithm first reproduced `2e575f98…`
  exactly. The public builder was corrected with our own
  [lzma1_noeos.c](../tools/lzma1_noeos.c) helper and synthetic index-node
  tests. It now reproduces the hardware-tested image byte-for-byte. The
  handoff L3 key values match the earlier supplied key; only file formatting
  differs.
- The second-car handoff also says CarPlay is **not installed**, no Apple video
  test ran after the display was restored, and EntryNav1 HMI/video integration
  remains unsolved. Those points do not change the EVFS root evaluation.
- Updated README, attack-vector, shell, evidence, second-car, builder,
  experiment-register and exploit-chain documentation. Our own car remains
  untouched; no vehicle writes were performed.

## 2026-12-30 — Exact HFS+ driver and kernel hardening assessed

- Recovered the 130.026.001 APPKERN from `swfl_0000246d`. Its Android boot image
  carries a ZV/LZF-compressed kernel. Parsing 2,825 compressed and 13 stored
  chunks produced 5,807,812 bytes with the stored CRC32 `e78c2bb0`, and the
  decompressed image contains the `3.1.10-WR3.0.2ax_standard` banner. The
  embedded gzip IKCONFIG yielded the exact 76,343-byte `.config`; embedded
  kallsyms recovered 30,118 symbols at a fixed text base of `0x80008000`.
- The exact `.config` has `CONFIG_HFSPLUS_FS=m`, `CONFIG_HFS_FS=m`,
  `# CONFIG_CC_STACKPROTECTOR is not set`, no KASLR/relocatable option, no
  security modules or seccomp, SMP and PREEMPT. The module has no stack-canary
  imports and the kernel is not Thumb-2.
- Decompressed AppFS `00002466` to its 169,738,240-byte UBI and extracted
  `hfsplus.ko`. The driver lacks the CVE-2012-2319 length checks at both
  `hfsplus_readdir()` copies (module-relative `.text` offsets `0x4bf8` and
  `0x4d3c`) and at `hfsplus_rename_cat()` (`0x4840`). The destination is a
  248-byte catalog-entry union, the length comes from on-disk B-tree fields,
  and `hfsplus_bnode_read()` copies the full request without a cap.
- The exact USB path is read-only: both stock `ceconn` configs set
  `MOUNT_READONLY=YES`, and the stock mount uses
  `MS_RDONLY|MS_NOSUID|MS_NOEXEC|MS_NOATIME`. `ceconn` recognises HFS+; Linux
  3.1 can autoload `hfsplus` by filesystem name from the delivered module tree.
  `vmostMMP` contains mount-watching/recursive-scan code and `bullet` has
  per-mount indexing paths, but the automatic enumeration chain was not
  observed live.
- The readdir overflow reaches saved return state 852 bytes from the buffer
  start, but it crosses the live `hfs_find_data` first and the normal cleanup
  path uses that overwritten object. A naive malformed image is therefore
  expected to panic rather than yield control. The vulnerability is confirmed
  offline; no exploit, benign HFS+ trigger, or root primitive exists.
- Added the [HFS+ USB feasibility assessment](hfsplus-usb-feasibility-2026-12-30.md)
  and updated the attack-vector, experiment-register, README and owner-baseline
  status. The white-screen observation remains unattributed and is not counted
  as a trigger or exploit.
- Confirmed that the project cannot attach a kernel console without opening the
  head unit. TRACE=1 exposes only userspace DLT over hybrid-mode network
  interfaces; OBD/ENET reaches the gateway, not that DLT service. The exact
  kernel has no netconsole, pstore, ramoops, kexec or crash-dump support, so a
  panic leaves no persistent trace. HFS+ is parked at static analysis until a
  UART-equipped spare or an emulated ARM32 test kernel is available.

## 2026-12-30 — KISU pre-verification extraction path identified

- Located `kisuswagnt`, `kisuswman` and the full KISU configuration/schema in
  the extracted 130.026.001 AppFS, and `/sbin/kisurecovery` in EVFS. The agent
  and manager run as root; the agent has `CAP_DAC_OVERRIDE`.
- Confirmed the agent's package names: SWPC `updNNNNN.bin`, SWIP XML files and
  SWUP `.bin` files. The SWIP `ctrlcommand` is a manifest element with
  `install`, `undo` or `reset`; it is not a separate UDS request.
- The `ScanMntPointAndCtrlCmd` → `ControlCommandCheck` path creates
  `/tmp/kisu/control_command_chk/` and calls a libarchive extraction helper.
  That helper sets disk extraction options `0xE7` and constructs each entry's
  destination from a prefix plus the raw archive pathname. `0xE7` omits
  `ARCHIVE_EXTRACT_SECURE_SYMLINKS` and `ARCHIVE_EXTRACT_SECURE_NODOTDOT`;
  the exact libarchive is 2.8.4.
- The extraction is filtered by an entry-name vector discovered from package
  content. Whether a traversal or symlink entry passes that filter is
  unresolved. SWIP/SWUP signature functions and A&S callbacks are outside this
  extraction chain, which makes pre-verification extraction a strong candidate
  but not yet a dynamically proven ordering.
- `kisurecovery` confirms root script invocation
  (`/usr/bin/timeout -t 120 /bin/sh`, `ExecuteScript`, `system()`), staging
  paths and overlay selection via `do_mount_overlay`. The exact script-selection
  inputs have not been traced.
- PSdZData supplies the exact binaries, XSD and config, but no SWPC/SWUP sample
  or package-signing key. `kiswb/F020` is an HSQLDB software catalogue, not an
  update container. Added the
  [KISU feasibility assessment](kisu-update-feasibility-2026-12-30.md) and
  updated README, attack-vector and Track K status. No update archive or
  payload was built or run.
- Added the [KISU bench test plan](kisu-bench-test-plan-2026-12-30.md). The
  four official update packages already in the local workspace provide real
  tarball/SWIP/SWUP baselines, but all four omit the optional `ctrlcommand`
  element. The plan keeps the filter trace and isolated extraction test ahead
  of any spare-unit work and uses marker paths only.

## 2026-12-30 — EVFS stock-restore method and offline kit checker

- Added a [stock-restore method](evfs-stock-restore-2026-12-30.md) covering the
  exact stock EVFS image, the per-car NCD/CPS and `/coding` backup, preservation
  of the F101/F15A baseline, `/var` switch cleanup and brick-recovery limits.
- Added the read-only [restore-kit checker](../tools/evfs_restore_kit.py). It
  verifies the stock SWFL and private backup structure, manifest, group
  lengths, coding bytes, F101 hash, F15A presence and pre-flash SVK baseline
  without reading keys or contacting a unit. The real stock SWFL hash was
  confirmed; synthetic tests cover valid, tampered, placeholder and diagnostic
  backups.
- Clarified that the second-car helper restored NCD/CPS and `/coding`, not the
  full F101 SVK. The `SWFL_00002465` `TYPE_46` placeholder remains open. The
  stock-EVFS reflash, retained-root coding restore and final field-mode boot
  are documented as a required bench drill, not a completed restore.
- The original `/var/opt/firewall/switch` value is not available on the
  unmodified car without root. It must be captured at the first root window
  before finalizing; the documented field value `02 1D` is only a fallback.
- Clarified the capture order. NCD/CPS, `/coding`, F101/F15A and the stock EVFS
  image are available before a flash; `/var` is not. The reported bootstrap
  branch skips rewriting the switch, so the first root window remains the
  correct point to capture it before the manual finalize write.
- Separated the TRACE/HUTR coding test from the EVFS run. TRACE=01 selects
  hybrid/DLT, not debug SSH; the EVFS flash does not need a coding write. A
  coding write test belongs on the bench after the restore path is proven.

## 2026-12-30 — EVFS toolchain audit and scope

- Verified the latest private second-car handoff manifest: 77/77 files OK.
  The stock and patched EVFS images, stock debug manager, flash client,
  finalize/cleanup helpers, coding backup/restore helper, corrected builder,
  private L3 key and coding keys are all present.
- Offline checks: the stock and patched images are recognised; the public
  builder reproduces the hardware-tested `2e575f98…` image from the exact
  stock SWFL; and the L3 key passes its direct self-test in the private
  environment. The flash client's `--dry-run` does not itself run that key
  self-test even though its message says image and key are valid; the actual
  flash and read-only identification paths do validate the key.
- Current tooling is deliberately pinned to `130.026.001`. The local PSdZData
  contains `010.006.019`, `130.016.001` and `130.026.001` EVFS builds, but
  full flash/coding-restore profiles exist only for `130.026.001`. Version
  generalisation is deferred until the current profile is validated end to
  end. The reusable part is the workflow; each firmware needs its own
  manager, geometry, flash, BTLD/key, coding and recovery profile.
- E-Sys is not installed. It is not required for the raw flash or, once root
  SSH is available, the project's NCD/CPS and `/coding` restore. It is the
  named repair route for the F101 SVK placeholder and a possible coding
  fallback for a responsive unit, but it cannot reach a dead BTLD/UDS or
  replace the vehicle-specific backup.

## 2026-12-30 — Public developer repositories compared

- Reviewed [BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) at
  initial release commit `70788f5` (MIT). It contains a public
  build/preflight/unlock/root-window/restore CLI, UDS transport and builder.
  The README states the manual procedure was bench-verified, while the complete
  CLI has not been rerun end to end.
- Running the public first-developer builder against our stock SWFL with the
  private Python environment reproduced its published `a44b39…` image exactly.
  The public builder leaves the active TNC index branch at 2,043 while the
  modified data node reports 2,046 and uses an EOS-form LZMA stream with a
  rewritten size header. The second developer's `2e575f98…` image updates the
  branch to 2,046 and uses known-size LZMA1 without an EOPM. Both images were
  reported as bench-tested on their respective units. The exact index-tolerance
  difference is unresolved; at that review our builder targeted the second
  image. The implementation policy was changed later the same day, below.
  Byte-level comparison adds that the first image stores the data-node CRC as
  the plain CRC32 of the body rather than the inverted convention used in stock
  and the second image, and it pads the node with `ff ff` rather than `00 00`.
  The node body and LZO payload are otherwise identical; the decompressed UBIs
  differ in exactly 11 bytes.
- The public first-developer `restore` command is not a complete field-mode
  restore. It preflights F101 (so cannot help when the unit no longer reports
  the expected BTLD/EVFS), defaults F15A to the reference car, has no voltage
  gate or automatic cleanup, leaves the `/var` switch untouched and does not
  restore coding or SVK. The second private client adds the per-car F15A,
  safety gates, cleanup and an unexecuted assume-BTLD stock fallback. *(This is
  the initial-release review; the v1.0.0 update is recorded below.)*
- The named second-car tooling repository,
  `lerngaertenforchheim/carplay-f31-entrynav`, is private and returned
  not-found. The accessible public repository under the same account is a fork
  of XanderSDK33's hardware teardown of a separate 110.x unit. At that date it
  reported Tegra 3/T30 and no async UART on its baseboard; Xander's later
  upstream README revised the SoC to T20 most likely but unresolved. Our exact
  130.026.001 kernel selects `CONFIG_ARCH_TEGRA_2x_SOC=y`; its physical
  findings must not be transferred to our branch without matching the hardware.

## 2026-12-30 — Public upstream update: BimmerSLO v1.0.0 and Xander issue threads

- Reviewed [BimmerSLO/entrynav1](https://github.com/BimmerSLO/entrynav1) at
  `caa2486` and release
  [v1.0.0](https://github.com/BimmerSLO/entrynav1/releases/tag/v1.0.0). Five
  commits since `70788f5` add multi-version EVFS patches, INI configuration, a
  Tkinter GUI, a windowed EXE build, the PSdZData-driven SSH Exploiter and an
  instruction to update the HU to the latest I-Step/PSdZData first. The release
  says the 130.026.001 manual path was bench-verified, while the packaged live
  CLI/GUI paths were not rerun end to end and the bench unit was offline for
  final packaging.
- Rebuilt all three first-developer EVFS profiles from our stock files with the
  private Python environment. The outputs match the published hashes:
  `010_006_019` -> `f18c8bb9…`, `130_016_001` -> `bcdc06fb…`, `130_026_001` ->
  `a44b39…`. The first two are offline-only; only 130.026.001 has a reported
  bench boot. Upstream's builder tests also passed.
- Decompressed all three first-developer outputs and compared them with stock.
  In each, the UBI is byte-identical outside the target data node's slot; the
  builder does not patch the TNC index node. It writes the plain CRC32 of the
  node body while stock stores the inverted CRC, uses `ff` padding where there
  is space, and emits EOS-form LZMA with the known-size header rewritten. The
  010 profile fills its 2,040-byte slot; the two 130 profiles use `ff ff`
  padding. The unresolved consistency question therefore applies to the new
  versions too, and they separately lack boot evidence. At that review our
  builder targeted the second developer's stock-consistent `2e575f98…` image
  for 130.026.001; the implementation image policy was changed later the same
  day, below.
- The new SSH Exploiter reads the HU inventory, compares BTLD/SWFL versions and
  stock-SWFL hashes, derives L3/L4 RSA keys in memory from the PSdZData
  security files plus the E-Sys logo passphrase, and checks the entered root
  password against the stock EVFS crypt hash (DES crypt on 130.x, MD5-crypt on
  010) before enabling the patch. This automates the documented L3/L4
  extraction path; it does not provide L5/F028 and does not sign a SWFL. The
  earlier SWE Creator re-signing claim remains unverified.
- At v1.0.0 the public CLI and SSH Exploiter still use the captured
  `F15A_DEFAULT` (or an INI override), and there is still no charger-voltage
  gate or automatic post-flash cleanup. The public `restore` is now more
  permissive about an unsupported/mismatched F101 but still needs a responsive
  UDS path, has no assume-BTLD fallback, and does not clear the debug switch or
  restore coding/SVK. The second developer's handoff remains the source for
  those per-car safeguards and the stock fallback.
- Checked the XanderSDK33 repositories again. The repository files remain at
  `8aafe66`; issue #1 now has 49 comments (was 44) and issue #2 has two
  comments. The latest Xander README corrects the 110.x SoC discussion:
  Tegra 2/T20 is now considered most likely from UART-boot zImage strings, but
  T20-versus-T30 is unresolved until an RCM PID read (`0955:7820` versus
  `0955:70xx/73xx`). The public 110.x teardown is Xander's work; the second
  developer's repository is a fork whose contribution branch was merged as
  PR #3. Current documents were corrected to stop attributing that teardown to
  the second developer and to stop presenting T30 as settled for that unit.
- The plaintext 130.x root credential was posted publicly in issue #1 on
  2026-12-29 by a commenter and corroborated in subsequent comments. We
  confirmed the value matches the private-handoff credential without printing
  it. The public BimmerSLO source files we scanned do not embed the plaintext,
  and our current public files do not either. The disclosure makes the login
  publicly known once debug/SSH is enabled; it remains a post-entry credential,
  not an entry route.
- Reviewed the community ESP32 USB-gadget test posted to issue #1 on
  2026-12-30. It emulated the supported ASIX AX88772B and D-Link DUB-E100 IDs
  in field and hybrid `TRACE=01` modes; both mounted but `asix.ko` did not bind
  and no link or listeners appeared. Only SMSC LAN9512, PL2303 and CDC-ACM
  elicited driver requests. This is negative emulation evidence, not a test of
  the physical adapters, did not reach full debug/F028, and did not test the
  claimed hybrid listeners on `eth0`. Track N and the direct-Ethernet
  assessment were updated accordingly; the EVFS route does not depend on it.
- Issue #2's Apple-authentication findings were added separately. `HasAppleAuth`
  is reported as an AFS variant property, and
  `API_APPLE_AUTH_CHIP_ON_OFF` as a readable/codable telematics item that was
  active in a live 130.008 read. Physical chip population is still unmeasured.
  This is a read-only CarPlay/iAP2 question, not a shell or projection result.
  See [apple-auth-variant-2026-12-30.md](apple-auth-variant-2026-12-30.md).
- BimmerSLO's v1.0.0 technical notes still attribute an earlier reboot loop to
  leaving the modified debug manager active. Xander's static analysis describes
  FIS as a detector, not a boot gate, and our extraction confirmed the FIS
  record rather than enforcement. The public material does not establish FIS as
  the cause of that loop. The safe procedure remains to restore the original
  manager before reboot; do not leave the temporary patch in place. See
  [public-upstream-update-2026-12-30.md](public-upstream-update-2026-12-30.md).
- No vehicle writes were performed. The owner's car and the project's own bench
  validation remain outstanding.

## 2026-12-30 — Implementation image policy: follow BimmerSLO v1.0.0

- The implementation's EVFS image now follows BimmerSLO/entrynav1's latest
  public builder at `caa2486` / v1.0.0. The `130.026.001` output is
  `a44b39fb064cad42d995dd956989d62603fbc15b07bd5fc7f0c1e8aa0d82e7d5`.
  The builder also produces BimmerSLO's `010_006_019` (`f18c8bb9…`) and
  `130_016_001` (`bcdc06fb…`) reference images; those two remain offline-only.
- The previous implementation builder generated the second developer's
  `2e575f98…` variant. That builder and its `lzma1_noeos` helper remain in the
  research `tools/` directory for the evidence record, but they are no longer
  the implementation path. The implementation now uses the standard `lzma`
  module plus `python-lzo` and has no compiled helper.
- The online unlock/restore/finalize/coding flow remains deliberately limited
  to BTLD `00001ABA` / EVFS `130.026.001`. The `build` command can produce all
  three upstream image profiles offline; it labels the two non-130.026.001
  builds as offline-only. The implementation's test suite now verifies all
  three BimmerSLO reference hashes and still has 20 passing offline tests.
- The unresolved image-consistency difference remains documented. This policy
  choice selects the upstream image; it does not establish why UBIFS tolerates
  the unchanged TNC index branch, plain CRC and EOS-form LZMA in that image.
- Documents, implementation README, security notes, attribution and tests were
  updated. No vehicle writes were performed.

## 2026-12-30 — Carlink/CCPA route assessed for the wired-phone goal

- Distinguished the three things called "Carlink": the native Carlink Android
  app (AAOS 10+, so an APK cannot run on EntryNav1); the Rust/Fedora
  `carlink_linux` receiver (modern GStreamer 1.0, GTK4/libadwaita and
  PipeWire/cpal, not runnable against the EN1 glibc 2.15 userland); and the
  CPC200-CCPA adapter. The adapter's host-facing side is a vendor-class USB
  device, while its female OTG port hosts a wired phone. It therefore removes
  the head unit's missing USB-device role from the phone path.
- The retained direct-wired EntryNav1 payload already targets the HU's own
  Apple authentication chip and GStreamer 0.10 display path. Its published
  gates remain unfulfilled because the display was dark during the earlier
  runs. The same `gst-launch-0.10`/OMX/X display pipeline is required by both
  the direct-wired and CCPA receiver routes.
- Checked the matching firmware facts relevant to a receiver: glibc 2.15,
  Xorg/X11, GStreamer 0.10.36, `nv_omx_h264dec` and
  `nv_gl_eglimagesink`, plus ALSA PCM configuration. These support using
  process-spawned GStreamer 0.10 for video without porting a modern GTK or
  GStreamer 1.0 stack. The T20 H.264 Baseline limitation, display stacking,
  audio-route ownership, input mapping and reverse/warning arbitration remain
  separate gates.
- Reviewed the public CCPA host protocol material and the `carlink_linux`
  protocol/init/heartbeat/input code for a headless port. No EN1 receiver was
  built or run. The next test is the retained display clip gate with the
  display on; the next dongle-specific test is a wired-phone session on a PC
  before any car-side port. The design, alternatives and stop conditions are
  recorded in
  [the Carlink build plan](carlink-entrynav1-build-plan-2026-12-30.md).
- No vehicle writes were performed.

### Follow-up: a third-party working CarLink app is reported

- An owner reports that another developer has their own Casto-CarLink-style
  application running on EntryNav. This is currently an unverified report, not
  an inspected artifact. Casto's public compatibility page as of 2026-12-30
  lists its CarLink product for NBT and says EntryNav is not yet supported, so
  the reported work should be treated as a separate custom application.
- If confirmed on the matching branch, it would show that launch, display and
  audio/input integration can be solved on EN1. It would not by itself provide
  an installer or prove safety/recovery. The questions to ask and the
  checks to run before using it are recorded in the addendum of the
  [Carlink build plan](carlink-entrynav1-build-plan-2026-12-30.md).
- No new vehicle action was taken.

### Open-source foundation checked

- Reviewed the public NBT and EntryNav2 projects against the first-generation
  target. The direct-wired CarPlay foundation is
  [deathwalker80/entry-carplay](https://github.com/deathwalker80/entry-carplay),
  GPL-3.0-only C99: Linux usbfs, the car's Apple authentication chip, iAP2,
  user-space NCM/lwIP and AirPlay. Its EntryNav2 hardware layer sits behind
  40 functions in five `cp_*_evo.c` files. Separate HMI/HUD pieces are
  PolyForm NC and are not required for the core.
- [SimonRenggli1/entrynav1-carplay](https://github.com/SimonRenggli1/entrynav1-carplay)
  already separates those 40 functions and provides a mock EntryNav1 HAL.
  We cloned it at `65d494a` with its pinned upstream submodule (`6377228`)
  and built it locally. `make deps`, `make test` and `make arm` succeeded;
  the host NCM, panel and mock tests passed, and the ARM artifact is a 32-bit
  hard-float ELF using only libc/libpthread/libdl/librt/libm with GLIBC_2.7
  as the highest symbol version found. GNU `readelf` was unavailable on this
  Mac, so `make check` itself did not run; LLVM `objdump` was used for the
  ELF inspection. This is a build result, not a hardware run.
- [valinet/nbt-aacp](https://github.com/valinet/nbt-aacp) and
  [JayJay3071/nbt-android-auto](https://github.com/JayJay3071/nbt-android-auto)
  provided the mature NBT behaviour and the GPL CarPlay lineage, but their
  Android Auto parts and several other components are PolyForm
  noncommercial and their platform code is QNX. EntryNav2's
  [Jiraiya43/EntryNav2-Android-Auto](https://github.com/Jiraiya43/EntryNav2-Android-Auto)
  is a thorough Linux protocol/platform reference but also PolyForm NC and
  EntryNav2-specific.
- The CCPA adapter route remains the permissively licensed alternative for
  wired Android Auto or both phone types:
  [carlink_linux](https://github.com/lvalen91/carlink_linux) is Unlicense and
  the CCPA protocol documentation is MIT. Its protocol, init/heartbeat and
  input logic can form a new EN1 daemon without depending on modern
  GStreamer/GTK. The proposed fork path and source map are in the
  [Carlink build plan](carlink-entrynav1-build-plan-2026-12-30.md#open-source-basis-what-to-fork-and-what-to-write).
- No head unit was contacted and no vehicle files were changed.

## 2027-01-01 — Primary CarPlay/Android Auto repositories reviewed

- Reviewed the current heads of the three primary repositories and the six
  offline projects identified by the owner. Full evidence, repository
  comparison and caveats are in the
  [project review](entrynav1-project-review-2027-01-01.md).
- `lerngaertenforchheim/ENTRY_NAV1-CARPLAY` and
  `entrynav-dev/ENTRY_NAV1-CARPLAY` share the same first three commits;
  `lerngaertenforchheim` is three commits ahead (`64275dd`, 2026-12-31), while
  community issues/PRs are active on the older `entrynav-dev` copy. The
  older repository description says CarPlay is working; its README states
  that only video in an older build works, without audio and with unstable
  sessions.
- The CarPlay project's author-reported physical-car result: visible
  wired-CarPlay video on one 2018 F31 LCI, SW 130.026.001, 800×480, through
  a third-party native 130 daemon/HMI plugin and an older software-decoder
  chain. Artifacts, no audio, high latency, resets/crashes and occasional
  reboots were reported. The newer FFmpeg `h264sb`/OMX-shim generation has
  host/QEMU tests only; live audio/focus via vMOST/AudioProcess remains
  unresolved. The third-party daemon/HMI plugin bundle is not published.
- The same repository contains `carplay-en1/`, a public GPL-3 EntryNav1 HAL
  for upstream `entry-carplay` (GStreamer 0.10 display, evdev touch, vMOST
  socket, upstream ALSA/source audio). It is not the chain that produced the
  reported video; it builds and has host tests but no end-to-end head-unit
  result. An open PR against the older copy fixes an evdev touch loop bug
  (one event replayed up to 16 times) and two tool warnings; it is not merged
  and its touch fix needs porting to the newer head.
- `SirNumb/entrynav1-android-auto` (Unlicense) appeared on 2026-12-31 with a
  native C Android Auto client, QEMU/IDEmu setup and a `v0.1.0-alpha` binary
  release. No physical-car or real-phone test is published; its own README
  mixes current and planned hardware-decode/footprint claims. Open PR #2
  says everything was tested on a PC only and identifies NEON code that
  would SIGILL on Tegra 2, usbfs bulk-transfer loss, USB-mode side effects,
  ALSA, picture blocking, OMX buffer ownership, TLS and input bugs. It is
  unmerged and adds tests. The current main also depends on external
  `micro_aap` and other sources not in the checkout.
- Broader offline work: Tsherkin's Android Auto receiver runs encrypted
  synthetic sessions and 60 generated frames on PC/public ARM QEMU but no
  live phone; mathisverleye's MINI CarPlay lab reaches the real iPhone
  certificate request but never completes authentication or projection;
  alpgucuk's surface adapter is host-only with open ILM/stride/issues;
  brobaini is synthetic replay; mahmoodali remains simulation plus HMI
  package maps; Simon's mock HAL links the GPL core but has no driver.
- New evidence in mahmoodali issue #2: a first-hand report of the original
  HmiMain3D booting in a full-system Tegra2 QEMU setup for 130.016.001,
  with offscreen Xorg, LayerManager and a dummy vMOST controller. Emulator
  code is not yet published; it is not 130.026.001, has no CarPlay/audio/
  camera integration, and has not been independently reproduced. It shows
  original-HMI emulation is progressing but is not a physical-car result.
- No head unit, phone or vehicle was contacted for this review. No vehicle
  files were changed.

## 2027-01-01 — XanderSDK33 on-car update and route corrections

- Reviewed XanderSDK33's repository from the previously recorded `8aafe66`
  through `a78037e` (README update dated 2026-12-30). The new heading says
  the SSH path is verified and the on-car hybrid read is working, but the
  README's own results table still marks the SSH root shell as "Not yet done
  (flash pending)." It reports offline preparation and a live DLT read, not a
  third flashed unit. See
  [xander-on-car-update-2027-01-01.md](xander-on-car-update-2027-01-01.md).
- The strongest new observation is a live DLT stream over ENET after setting
  CAFD `00000DED` group `3004` byte `0x30040B` from `00` to `01`. The report
  says a local one-lease, MAC-whitelisted DHCP server was mandatory; the HU
  received `169.254.99.50` and TCP 3490 answered. The summary gives 260
  seconds and 22,919 packets. No raw capture is linked, only 3490 is described
  as observed, and no physical USB adapter was tested. The DHCP address
  belongs to that setup and does not replace the `192.168.0.2` layout for the
  supported USB-Ethernet adapters.
- Xander reports that its unit labelled "110" has the same
  `debug_mode_manager-3.9.0` hash as the `130_026_001` target:
  `85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4`.
  That matches our existing stock-manager hash and supports applying
  `130_026_001` research to that reported unit. It does not establish that
  every "110" unit is identical or widen the validated flash profile. The
  reported stock SWFL size/hash and local L3/L4 derivation also agree with
  our earlier verification; Xander's flash remains unexecuted.
- Xander's on-car DLT sessions are also reported as negative for a naive
  SWIP-on-USB-root test. Its explanation is that KISU uses internal
  `/aufs/kisu/swip` and did not map the USB mount; a hand-built SWIP was
  rejected for using `magnetimarelli.com/...` instead of the reported
  `bmw.com/2008/spc.data.swip` namespace. This conflicts with our exact
  `kisuswagnt` analysis, which found mounted-USB scan entry points and the
  libarchive/control-command extraction chain. No filtered log, mount trace
  or manifest is linked. KISU remains an unresolved offline/bench track, not
  a closed route.
- The new route notes are consistent with our existing owner-route verdict:
  F028 in extended/debug sessions returns `7F 31 7E`; an online ISTA session
  inside programming mode is reported to trigger it and reach the hybrid/DLT
  state, but not a shell. D-Bus is described as Unix-socket-only and thus a
  local post-exploitation surface. The author stands down from `ceconn`
  accessory fuzzing for brick-risk reasons; that is a risk decision, not a
  technical closure.
- The README now rules out Fusée Gelée on Tegra 2/T20 and removes it from its
  viable routes, but still calls that unit most likely T20 and unresolved
  until an RCM PID read. We record the conclusion as provisional. Card-edge
  UART/RCM remains an unvalidated physical fallback in this repository until
  the SoC and applicability are measured.
- The update lists post-SSH Android Auto over USB, OEM-HUD turn-by-turn and
  HUD speed-camera warnings as future goals. These are proposals, not entry
  routes or demonstrated capabilities, and are recorded alongside the
  separate [CarPlay/Android Auto project review](entrynav1-project-review-2027-01-01.md).
- The README, attack-vector assessment, shell-access assessment, KISU
  assessment, experiment register and upstream-update note were updated with
  the new evidence and its limits. The two previously uncommitted local
  CarPlay/CCPA research documents were also added to this repository. No head
  unit, phone or vehicle was contacted, and no vehicle files were changed.

## 2027-01-01 — Live EVFS run completed on the project car

- Using the safety-guarded `entrynav-dev/entrynav1` fork, the owner completed
  the EVFS unlock on the project's own 130.026.001 car. The run used the
  pre-flight complete NCD/CPS + `/coding` backup, the charger-voltage gate, the
  EVFS fast-mode path, automatic stock-EVFS/coding restore and the complete
  `/coding` restore helper.
- The run returned `STOCK RESTORE OK`, `CODING RESTORE OK`,
  `FINAL MODE CHECK OK: normal`, an unchanged 24-entry SVK, and
  `RESTORE OK: CAFD, NCD/CPS and /coding verified; HMI active`. E-Sys was not
  required on this car.
- The car remains in the deliberate debug state: `/var/opt/firewall/switch` is
  `04 86`, stock `debug_mode_manager-3.9.0` has SHA-256 `85d94a…`, debug status
  is active and root SSH was live. The private original-switch snapshot is
  `08 24` mode `0600`, which is the value to restore later. The captured field
  value differs from the generic `02 1D` reference.
- A separate post-run F101 read returned 24 entries and a response byte-identical
  to the pre-flash backup, including the single BTLD record. This independently
  confirms the SVK state reported by the run log.
- The six live `/coding` files matched the pre-flash backup by MD5.
- The car was revisited after its uptime had reset. Debug mode, stock debug
  manager, switch `04 86` and root SSH were still present after that normal
  reboot. A controlled long cold-power/battery-disconnect test has not been
  done. The optional original-switch restore was not run; final CheckMemory
  and failed-flash recovery remain open. See
  [live-evfs-run-2027-01-01.md](live-evfs-run-2027-01-01.md).

## 2027-01-01 — USB-only research repository opened

- Created and published the USB-only research repository (now
  [usb-research/](../usb-research/README.md) in this repository).
- The repository records the live KISU baseline, exact binary hashes, the
  menu-gated USB scan trigger, safety gates and a staged test plan. A
  credential-free SSH helper and offline tests are included; no credentials,
  firmware or raw captures are committed.
- Live KISU inspection confirmed `kisuswagnt`, `kisuswman`, `kisurecovery`,
  `kisuconf.ini`, the SWIP XSD and libarchive 2.8.4 match the known
  130.026.001 artifacts. The service runs as root; `/aufs/kisu` is read-only;
  no USB mass-storage device was attached during the baseline.

## 2027-01-01 — First root-level system map and attack-surface audit

- With root SSH, collected the first full live inventory: systemd units,
  users/groups, all TCP/UDP listeners with owners, interface addresses,
  iptables filter/NAT/mangle tables, D-Bus names and setuid/setgid files.
- The unit identifies as `tegraid=20.1.4.0.0` / hardware `p852` with a
  Linux 3.1.10 Wind River ARMv7 userspace. DLT reports daemon `2.9.0`.
- The firewall has default `DROP` policies. In debug mode, SSH 22, DLT 3490,
  and the root-owned NATP (2011/6010) and WiCoME `scp` (2021) services were
  confirmed reachable by TCP connect from the ENET laptop. The downloaded live
  field/hybrid profiles close the NATP and WiCoME ports, so those are
  post-debug candidates rather than initial entry points. DLT is allowed by
  field-hybrid; SSH is debug-only. No listener was present on 3804, 3806,
  48925, 65200 or 6801 during the capture, despite some allow rules.
- Many other services bind on 0.0.0.0 but are dropped by the firewall. The
  debug `usbDLink0` chain would expose additional listeners including vMOST
  (1038) and `hifituner_srv` (20000); no physical USB adapter was present.
- Wrote [system-architecture.md](system-architecture.md) and
  [live-root-audit-2027-01-01.md](live-root-audit-2027-01-01.md). No request
  was sent to the newly identified root services.

## 2027-01-01 — Private pre-experiment system backup

- Began raw backups over SSH with password-file authentication: NAND
  `nanddump` data-only and OOB-only captures, eMMC `dd`, gzip transport and
  per-file integrity checks.
- Verified and retained nine artifacts before the owner left the car:
  `mtd0`/`mtd1` clean and OOB, the 4 MiB eMMC header, `mmcblk0boot0/1`,
  `/var` (`p1`) and `/home` (`p2`). The interrupted `p3` transfer failed gzip
  integrity and was discarded.
- On return, completed all remaining critical captures. Sixteen retained
  files passed integrity checks: p3-p6 eMMC, the logical rootfs tar, and
  data-only mtd2/mtd3. Total retained data was about 4.1 GB.
- The on-unit gzip path was CPU-bound, so the larger p3/p6/mtd2/mtd3 captures
  were transferred raw with complete markers and rebuilt raw manifests.
  OOB-only `nanddump` failed for mounted mtd2/mtd3 (`MEMREADOOB64` EINVAL,
  `MEMREADOOB` EFAULT); their data-only images are not raw-NAND clones.
- The approximately 26 GB navigation `p7` partition remains unbacked. A 2 TB
  external disk has ample room, but the transfer is a multi-hour job and may
  be done in a dedicated session.
- These are private data snapshots, not a tested restore method; no vehicle
  image was written back. See
  [private-backup-2027-01-01.md](private-backup-2027-01-01.md).

## 2027-01-01 — Clean USB insertion, KISU trigger and read-write mount

- Inserted a freshly FAT32-formatted USB stick with only macOS metadata files.
  CEConn mounted `/dev/sda1` under `/media/<volume-uuid>`; the media stack
  indexed it and found no playable files.
- The mount was read-write with `nosuid,noexec,noatime`, although both CEConn
  config files say `MOUNT_READONLY=YES`. DLT recorded the CEConn worker's
  `coding_ro:false` mount configuration and flag 1034, which lacks
  `MS_RDONLY`.
- Static inspection of CEConn's `IsMountReadonly()` found a custom-environment
  branch that uses a coding/runtime value instead of the configuration string.
  This is not caused by the EVFS patch, debug manager, firewall or SSH. The
  vehicle coding was restored from the pre-flash backup and matches, so the
  read-write mount was most likely the car's original behaviour; a field-mode
  comparison is still needed to prove that historically.
- This invalidates the HFS+ assumption that CEConn mounts all removable
  filesystems read-only. The HFS+ read-only-based reachability and
  write-side-effect limits must be rechecked on a bench; no HFS+ image was
  tried.
- Insertion alone and opening the Software Update screen (Show current
  version / Update / Restore) produced no KISU scan. Selecting **Update** made
  KISU enter detection, scan `/media/<volume-uuid>`, set the SWE-name count to
  zero and report `No Valid updated in the USB medium`. No `/tmp/kisu`
  extraction directory or `control_command_chk` content was created.
- The DLT sequence included `Read Packages for SWIP signature`, `Reading SWIP
  signatures`, `ThreadScanDirectoryByFilter`, `Scan successful` and
  `Finished ReadPackages:`. This resolves the earlier scan-location conflict:
  KISU does scan the mounted USB path in this build. The previous on-car
  negative may reflect a different menu state or file layout.
- This does not show a SWIP/SWUP extraction or a control-command path; no
  update package was on the stick. The live record is in the
  [USB trigger test](../usb-research/docs/clean-usb-trigger-test-2027-01-01.md).

## 2027-01-01 — KISU USB root file write and USB-Ethernet reconnaissance

- A loose, signed `SWIP_00001E40_130_017_033.xml` on the USB root was ignored:
  the Update scan looks for an `UPDxxxxx.bin` container.
- KISU's entry-name regexes are compiled with flags `0xB`; the target glibc
  2.15 interprets that as `REG_EXTENDED|REG_ICASE|REG_NOSUB`, not
  `REG_NEWLINE`. A locally generated newline-name probe that had appeared valid
  under macOS constants was rejected on the car before extraction.
- A PAX `UPD99997.bin` with SWIP names `SWIP_00001E40_130_017_033.xml`
  (symlink to `/var/tmp/entrynav-kisu-probe-7f3a`) and
  `SWIP_00002450_130_017_034.xml` (hardlink-with-data pointing at the first
  extraction path), plus a dummy `SWUP_0000ABCD_130_017_034.bin`, reached
  `Read Packages for SWIP signature`. KISU extracted both SWIP entries into
  `/tmp/kisu/` and the hardlink body replaced the root-owned marker. DLT then
  recorded `Aborting installation`; no SWUP was installed.
- The two SWIPs need distinct SWE IDs because KISU keeps only the latest version
  per ID. The extraction helper uses libarchive 2.8.4 with options `0xE7`,
  filters by pathname but not entry type, and omits secure symlink/no-dotdot
  protection. The `../` regex gate blocks path traversal; the escape is a
  regex-valid SWIP symlink plus a hardlink-with-data.
- The test ran with the car already in deliberate debug mode and used a
  harmless marker first. The final `/var/opt/firewall/switch` payload (`04 86`)
  was built and replayed against the exact libarchive source but has not been
  tested on the car. A stock/field-mode transition and a no-cable interactive
  shell remain open. Details:
  [KISU root file-write report](../usb-research/docs/kisu-root-file-write-2027-01-01.md).
- A debug-mode built-in ASIX AX88772B test adapter enumerated as USB
  `0b95:772b`, bound `edimax_asix`, was renamed to `usbDLink0`, and received
  `192.168.0.2/24`. It showed `NO-CARRIER` as expected without an Ethernet
  patch cable. This validates the car-side USB-Ethernet route; the SSH link
  was not tested because a standard RJ45 cable was unavailable.
- The head unit also has SDIO Wi-Fi hardware (`uap0` on the Tegra SDIO bus),
  `uaputl`, and an existing dnsmasq profile for `172.16.222.1/24`. The debug
  firewall only allows DHCP/DNS on `uap0`. A built-in-AP SSH path is therefore
  a candidate for a no-adapter interactive shell, while an in-band USB-stick
  command runner is the fallback that requires no network.

## 2027-01-01 — Built-in Wi-Fi AP test and antenna constraint

- The SDIO module is a Marvell SD8688-B1/RF868X/FP44. The vendor `uaputl`
  accepts a WPA2-PSK/AES-CCMP profile and reports the radio on and BSS
  started. The driver's transmitted-frame counter advances while the BSS is
  started and stops when the radio is turned off. The interface still reports
  no carrier, and no external client joined it.
- The first client test used the laptop's live scan. `networksetup` returned
  `Could not find network` and the laptop remained on its previous Wi-Fi;
  therefore no DHCP or SSH step was reached. The temporary firewall and AP
  changes were runtime-only and cleaned up; no persistent car file changed.
- [valinet/nbt-aacp](https://github.com/valinet/nbt-aacp/blob/main/docs/WIRELESS-LOCAL-WIFI.md)
  and [PR #72](https://github.com/valinet/nbt-aacp/pull/72) use the same
  SD8688-B1/RF868X/FP44 class of module. They report that the **car's Wi-Fi
  antenna is required**: with it a phone at the dashboard was measured around
  -43 dBm; without it, one car was at -80 to -87 dBm at the head unit and
  another's AP was not visible to a laptop at all. Their
  [onboard Wi-Fi implementation](https://github.com/valinet/nbt-aacp/blob/main/src/wifi/wifi_onboard.c)
  also records a driver state where the BSS reports started and successful but
  is not on the air until `sys_cfg_ap_mac_address` is explicitly set after
  `ifconfig up`.
- A retry using that known-good-style bring-up sequence and an explicit AP MAC
  address was still running when the car became unreachable (off/asleep). Its
  completion and final AP state are unverified.

The built-in AP is therefore not a universal no-extra-hardware route. A second
client test on 2027-01-02 with the explicit-AP-MAC setup described above also
failed with `Could not find network`, so the built-in AP is closed for this
car; it remains optional only on cars known to have the Wi-Fi antenna.

## 2027-01-02 — All-USB udev root command runner demonstrated

- With the car in deliberate debug mode, an all-USB root command channel was
  demonstrated using udev 173. A temporary block-device rule on FAT32
  partition insertion launched a detached root handler, which waited for
  CEConn to mount the stick and then executed a harmless script from the stick.
  A real remove/reinsert cycle produced output on the stick containing
  `uid=0(root)`.
- The tested rule was appended to the existing
  `/etc/udev/rules.d/96-ethDLink.rules` (preserving the two USB-Ethernet
  rules) and delivered through KISU. Two **Update** selections were required:
  the first extraction pass left only the symlink, and the second wrote the
  rule. KISU then rejected the placeholder SWIPs and aborted; no update was
  installed. The temporary test rule was removed, leaving the original backup
  on the car and locally.
- The head unit was rebooted with the stick inserted. The installed rule
  persisted, loaded at boot and executed the stick script as root; the output
  file again showed `uid=0(root)`. The test and install were performed while
  the car was in deliberate debug mode, with OBD ENET root available as a
  fallback.
- The original field switch `08 24` was then restored through the debug root
  shell and the head unit rebooted. OBD SSH (22) and DLT (3490) closed while
  UDS discovery remained reachable. The KISU-installed udev hook still ran the
  stick script as `uid=0(root)` at boot; the stick output reported
  `switch_b64=CCQ=` (base64 for `08 24`). This verified field-mode operation
  of the already-installed runner without ENET root.
- The owner chose to leave the car in field mode. KISU installation starting
  from field mode, the KISU debug-switch payload, the USB debug-restoration
  branch and a full failed-flash/cold-power recovery test were still untested
  at this point; the subsequent tests are recorded below. The channel is
  batch-style, not an interactive PTY. The live KISU payloads, stick scripts
  and vehicle-specific evidence stay private.

## 2027-01-02 — USB debug recovery, KISU switch payload and clean field-mode install

- **USB restore-debug branch verified.** Starting in field mode with switch
  `08 24` and OBD SSH/DLT closed, inserting the stick with a `restore-debug`
  marker made the installed udev hook write `04 86`, verify the bytes, record
  `uid=0(root)`, consume the marker and reboot. The head unit returned in
  debug mode with root SSH and DLT open. The stick output showed
  `switch_b64=BIY=` after the reboot, the marker became
  `restore-debug.used`, and no reboot loop occurred. This recovery path
  requires an already-installed hook.
- **KISU debug-switch payload verified from field mode.** A KISU package
  containing a symlink to `/var/opt/firewall/switch` and inline bytes `04 86`
  was processed while the car was in field mode. After two **Update**
  selections and a manual restart, the switch read `BIY=`, OBD SSH/DLT were
  open and the boot history showed the field boot with `switch_b64=CCQ=`
  followed by the debug boot with `switch_b64=BIY=`. No `restore-debug` marker
  was present and the earlier USB recovery proof was unchanged, so this write
  came from KISU.
- **Clean field-mode KISU install verified.** The original 581-byte
  `/etc/udev/rules.d/96-ethDLink.rules` was restored from the verified backup,
  the switch was set to `08 24`, and the car was booted back into field mode
  with no USB hook. KISU then overwrote the 96 rule from that field-mode
  start. After one manual head-unit restart, the new hook executed a stick
  script as root in field mode; the stick output showed `uid=0(root)` and
  `switch_b64=CCQ=`. The installed rule was 1294 bytes and matched the known
  hook payload, while the original backup was unchanged. The switch-history
  log had no line from the clean field-mode boot before KISU, then the
  post-install field boot and the later debug boot, confirming that the hook
  was absent before the installation. The car was returned to field mode
  after verification.
- **Abort-only package limits.** In the rule-install test, the first
  **Update** selection left only the SWIP symlink; a second selection
  extracted both entries and wrote the target. KISU then failed XML/schema
  validation and recorded `Aborting installation`; it did not reboot. The
  installed rule and switch state became active only after a manual head-unit
  restart. This is a property of the test flow, not a normal signed update.
  The live payloads, stick scripts and vehicle-specific evidence stay private.
- **State after these tests.** At this point the car was in field mode with
  the original `08 24` switch, OBD SSH (22) and DLT (3490) closed, UDS
  discovery working, and the KISU-installed udev hook present. The stick held
  the instrumented runner and proof files, with no KISU package left on it.
  The subsequent uninstall is recorded below.

## 2027-01-02 — Test hook removed and car returned to clean field mode

- The installed KISU udev hook was used one final time with the one-shot USB
  `restore-debug` marker to regain debug root. The car then had the 1294-byte
  hook rule and the original 581-byte backup.
- The original rule was copied back to
  `/etc/udev/rules.d/96-ethDLink.rules` and udev reloaded. The restored file
  was 581 bytes and matched the known original. Searches of
  `/etc/udev/rules.d`, `/lib/udev/rules.d` and `/run/udev/rules.d` found no
  runner reference or hook comment; the other rule files were unchanged. This
  removed the persistent USB root command channel.
- Test packages, the runner copy, proof files, switch-test files and the
  backup copy in `/var/tmp` were removed. Only the unrelated `seamlog` system
  file remained.
- The switch was set back to `08 24`, then the head unit was rebooted. Final
  field mode was confirmed with OBD SSH and DLT closed. After that boot the
  USB stick's last proof was unchanged (no new runner output), confirming the
  hook no longer runs; its remaining test files were removed on the Mac.
- Final state: field mode, original 96 rule, no udev hook, no test files or
  USB stick in the car, and OBD SSH/DLT closed. The earlier EVFS/coding/SVK
  restore remains in place. The proposed E-Sys factory-image flash was not
  performed.

## 2027-01-02 — CarPlay best run and Android Auto route/test preparation

The CarPlay and Android Auto work has its own directories and indexes:
[`docs/carplay/`](carplay/README.md) and
[`docs/android-auto/`](android-auto/README.md). The cross-project evidence
review is [`docs/entrynav1-project-review-2027-01-01.md`](entrynav1-project-review-2027-01-01.md).

### CarPlay

- The current repository is `entrynav-dev/entrynav1-carplay` (renamed from the
  earlier `entrynav-carplay`/`ENTRY_NAV1-CARPLAY` names), main `d6b19a0`.
- A short 2027-01-02 live run on the F31 demonstrated audible CarPlay audio, a
  responding volume knob, moving video and working iDrive input together for
  the first time. It used 15 fps/two decoder threads, ALSA/JACK, the 24.0C
  AuxIn replacement with CM `0x0100`/the F4 chain, `rhmi_proxy` and a
  persistent big-endian E5 bridge. About 858 frames were decoded.
- The run was not completely fluid and lasted only about four minutes. The
  AuxIn 24.0C replacement and big-endian bridge are not in the public tree;
  the tracked bridge still models the old little-endian layout. The chain is
  non-persistent, the CM `0x0100`→`0xC7` transition and duplicate ResultAck
  remain open, and voice/prompts/calls, camera priority, long sessions and
  other units are untested. PR #2 (touch-loop/tool warning fixes) remains
  open.
- The previous 2027-01-01 run had already achieved about 45 minutes of clean
  20 fps video and input with audio disabled. The earlier “no audio” status
  is historical, not current. The public GPL `carplay-en1` HAL is still a
  separate route and has not run end-to-end.
- Details and prioritized work: [CarPlay index](carplay/README.md) and
  [next actions](carplay/entrynav1-carplay-next-actions-2027-01-02.md).

### Android Auto

- Under the owner's **no-new-hardware** requirement, CCPA/Carlink and
  aftermarket boxes were removed from the recommended routes; they remain
  reference material only. The primary route is direct wired native Android
  Auto on the existing phone and EntryNav1.
- Primary implementation/upstream:
  [`SirNumb/entrynav1-android-auto`](https://github.com/SirNumb/entrynav1-android-auto)
  main `d8a035f`, `v0.1.1-alpha`. It supplies USB AOA, NVOMX and OpenH264
  decoder builds, ALSA/microphone code, vMOST input, menu triggering,
  reconnect and host tests. Its active contributor fork and open PR #3 add
  fatal-signal reporting.
- The target car's live boot confirms the Tegra 2/T20 family
  (`tegraid=20.1.4.0.0`, machine `p852`). The CarPlay measurements remain the
  direct decoder evidence: Baseline and Main/CAVLC decoded, while
  Main/CABAC, High/CAVLC+8×8 and High/CABAC+8×8 were black. Android Auto can
  advertise `MEDIA_CODEC_VIDEO_H264_BP`, so the physical AA test must capture
  the real phone's SPS/PPS rather than assuming the CarPlay profile or a
  software decoder requirement.
- The public IDEmu EntryNav1 fork (`SirNumb/IDEmu`, commit `05ea53b`) boots
  the stock HMI in an isolated QEMU guest with user-supplied firmware. The
  author reports a real Samsung Galaxy Z Flip5 AA session there with
  Waze/Spotify and focus-ring input. This is real-phone/emulated-HMI
  evidence only, not physical USB AOA, NVOMX, ALSA/vMOST or display timing.
- The full [EntryNav-Research issue #4](https://github.com/salihsavuran/EntryNav-Research/issues/4)
  and [`Tsherkin/bmw-entrynav-android-auto`](https://github.com/Tsherkin/bmw-entrynav-android-auto)
  were reviewed. Tsherkin provides the stronger offline pixel/focus test
  oracle (60 generated 800×480 Baseline frames compared with FFmpeg,
  fragmented encrypted transfers, display-focus release/reacquire), but its
  ARM path is GStreamer 0.10 CPU decoding and it has no live phone, NVOMX,
  audio or EN1 display result. It is a test reference and possible fallback,
  not the primary hardware base.
- Upstream decision: improve and upstream SirNumb rather than start another
  receiver. Its active issues/PRs and target-specific code make it the best
  base; its outstanding gaps are exactly the EN1 integration gates. The
  main source caveat is that the referenced GPL `micro_aap` sources are not
  in the repo/release and the `ref_limcet/custom_ui` public path did not
  resolve. The exact source revision is needed before source-level rebuilds;
  IDEmu's PolyForm Noncommercial code must stay out of the AA client tree.

### Test preparation

- Physical Android Auto testing is **not yet run**. The first car test is
  USB/AOA plus decoder/stream capture, with the H.264 dump and logs; it is not
  a claim of visible display, correct pixels, audio, input ownership or
  safety.
- The next sessions are sequenced in the
  [car-validation matrix](android-auto/entrynav1-android-auto-car-test-matrix-2027-01-02.md):
  decoder/transport, read-only display reconnaissance, visible display/focus,
  input ownership, audio (targeting the A4A/JACK route), lifecycle,
  RVC/PDC/warning priority and then performance/compatibility/install.
- `tools/analyze_aa_h264_dump.py` parses the new AA H.264 dump and compares
  its profile against the measured decoder envelope. Its offline tests pass.
  No car, phone or vehicle was contacted during these reviews or the test
  preparation.

## 2027-01-02 — BimmerSLO Android Auto/HUD roadmap issue reviewed

- Read [BimmerSLO/entrynav1#3](https://github.com/BimmerSLO/entrynav1/issues/3)
  in full: 7 comments, last updated 2027-01-01 03:15 UTC. It adds no newer
  physical Android Auto result.
- The thread predates the public AA release. Its original proposals — reuse
  the iPhone iAP2/AOAP transport or run an openauto-style head — are
  superseded by the direct SirNumb client. SirNumb's own comments confirm the
  real Samsung Galaxy Z Flip5 session was inside IDEmu, with host RTX GL over
  virtio-serial and ADB/TCP rather than physical USB AOA/NVOMX.
- The thread records the licence correction (core Unlicense; third-party
  dependencies retain their own licences) and Xander's request for the
  `micro_aap`/mbedTLS/nanopb/ILM build inputs. This is consistent with the
  unresolved public-source gap for the GPL `micro_aap` revision.
- Xander proposed two adjacent modules: `dual-bt` and `bt-a2dp-bridge`. They
  are not part of the public AA tree and have no on-car test. The BT-A2DP
  loopback is now recorded as a later fallback audio idea in the
  [car-validation matrix](android-auto/entrynav1-android-auto-car-test-matrix-2027-01-02.md),
  not as a primary route.
- Discrepancy logged: a 2026-12-31 maintainer comment says the client sends a
  graceful `ByeByeRequest`, but the current README and source say `micro_aap`
  has no call for it and only observe a phone-initiated goodbye. The later P0
  run logged `sending graceful ByeByeRequest`, so the comment is confirmed
  for the release and the README is stale. The lifecycle test still requires
  a physical USB shutdown/reconnect check. This does not change the next
  decoder/USB car test.

## 2027-01-02 — IDEmu EntryNav1 P0 environment reaches stock HMI

- Built the public IDEmu EntryNav1 environment (fork commit `05ea53b`) using
  the four authorized 130.026.001 SWFLs from the full local PSdZData set:
  `00002465`, `00002466`, `0000225e` and `0000225f`.
- The build had to be patched locally for the current `ubi-reader` 0.8.12
  API: the package renamed `process_reg_file` to `_process_reg_file`. With
  that fallback, image assembly completed.
- The ARMv7 QEMU guest cold-booted the unmodified `HmiMain3D` to the ordinary
  800×480 main menu. The guest has `/usr/bin/en1_aa` and `/usr/bin/en1_aa_menu`
  from the verified `v0.1.1-alpha` release, and the dev command channel on
  `127.0.0.1:9001` works.
- No Android phone was connected to ADB at this point, so the real-phone
  `EN1_AA_DUMP_H264` capture did not start. This is local emulator evidence,
  not a vehicle or physical-AA result.

## 2027-01-02 — Real-phone Android Auto profile captured in IDEmu

- Connected a Samsung SM-S928B (Android 17, Android Auto
  18.2.664664-release) to the P0 IDEmu environment over wireless ADB and
  started Android Auto's developer head-unit server. The current
  `v0.1.1-alpha` software `en1_aa` client completed service discovery and
  opened the video, input, microphone, Bluetooth and audio channels.
- The stock HMI was replaced by the Android Auto map/music UI at 800×480.
  After stopping the client, the stock HMI menu returned. The shutdown log
  contained `[AA] sending graceful ByeByeRequest`, so the README's "No
  goodbye to the phone" limitation is stale for this release.
- The captured H.264 dump is 1,047,601 bytes with 1,478 NAL units / 1,476
  picture starts: 1 IDR/I, 1,475 P and no B slices. SPS/PPS parsing and
  ffprobe both report **H.264 Baseline Profile 3.1, profile_idc 66,
  constraint flags 0x80, 800×480, CAVLC, 8×8 mode off**. The analyzer
  classifies it as inside the measured T20 decoder envelope.
- Scope: this is real-phone/emulated-HMI evidence. It does not test physical
  USB AOA, the T20 NVOMX decoder, real ALSA/vMOST audio, live LayerManager,
  camera priority or car safety. It does remove "which profile does the
  phone send?" as an unknown for this phone/AA version and makes the P1 car
  hardware-decode test worthwhile.

## 2027-01-02 — App packaging and USB delivery boundaries recorded

- Added [apps/README.md](../apps/README.md) as a planning area for packaging
  EntryNav1 applications and services for USB delivery.
- Boundary decision: the host GUI, app catalog/selection, USB preparation and
  result display stay with the host-side USB tool. The GUI is not moved into
  the car-side tools repository. The three Install / Return to field mode /
  Uninstall tasks remain separate from a future Apps area.
- Boundary decision: `entrynav-appmgr` remains the car-side root installation
  engine in `entrynav-tools`, not a module of the host USB transport. A future
  car-side Apps page is an HMI-plugin consumer of installed state and a narrow
  appmgr service interface; it is not a package downloader or installer.
  CarPlay, Android Auto and similar runtimes remain in their own repositories.
- The KISU hook is the root trigger and one-time bootstrap/recovery path. It
  is not the routine per-application installer. Normal delivery requires a
  restricted appmgr USB trigger, result file, package verification and a
  lifecycle that accounts for removing both mechanisms.
- Format decision: use and extend appmgr's shell-friendly `manifest`,
  `files.tsv` and payload layout. The inspected base rootfs has `sh`, `bash`,
  `awk` and `sed`, but no Python/`jq`/Node parser; JSON is acceptable for a
  host-side catalog but should not become a car-side dependency. The catalog
  and version selection stay on the host, and the car never fetches code from
  GitHub.
- Projection apps are not simple HMI-plugin packages. The target model is a
  shared projector-core package plus separate CarPlay/Android Auto service
  bundles containing daemons, libraries, HMI plugin assets, service units,
  configuration and licence metadata. Service bundles, signatures/hashes,
  upgrades, rollback and a restricted trigger remain future appmgr work; the
  current appmgr is unsigned, HMI-plugin-only and has none of those features.
- Prototype sequence: first stage and run the Android Auto test kit under
  `/tmp` through the KISU hook, using ENET/SSH only as a development aid; then
  bootstrap appmgr and install the existing Dev Tools HMI plugin persistently;
  then add the host Apps/catalog preparation view; then service-bundle support
  and the CarPlay/Android Auto packages. A car-side generic Apps page is later
  and does not block the first packaging demonstration.
- No app catalog, host Apps page, package signature, service-bundle installer,
  USB app trigger or car-side Apps page was implemented by this record. No
  car, head unit, phone or USB action was performed.

## 2027-01-02 — Internet, Wi-Fi RF path and Bluetooth access assessed offline

- Added [connectivity-and-Bluetooth-access-2027-01-02.md](connectivity-and-bluetooth-access-2027-01-02.md)
  to separate three questions that had been conflated: headunit internet
  through the TCB, the failed built-in Wi-Fi AP, and a possible Bluetooth
  shell.
- TCB finding: the live `ecm0` interface and `PKTCB` configuration point to a
  real telematics modem, but the captured state had no TCB default route or
  active NAT chains. The `/var` provisioning is BMW service-oriented, not a
  consumer internet APN. The TCB is a separate ECU with its own SIM and
  authorisation, so headunit root can add routes/NAT but cannot create a
  general internet bearer. Do not probe `/dev/ttyTCM0` with arbitrary AT
  commands because of the eCall/BMW Assist role. The decisive future test is
  one temporary public-IP route through `160.48.199.226` after opening the
  normal online service, then removing it.
- Wi-Fi finding: the Marvell SD8688-B1 radio starts its BSS and advances its
  transmit counter, but no client saw the network. The "antenna A/B" setting
  is software-only. Same-module public data and the retained EN1 RFQ text
  ("Wi-Fi deleted" and no external WLAN connector) make a missing or
  ineffective antenna/RF path the leading explanation; it is not a physically
  confirmed diagnosis. This does not provide an internet upstream and station
  mode remains untested.
- Bluetooth finding: Bluetooth is not the CarPlay or Android Auto session
  transport. Both use USB for wired projection and Wi-Fi for wireless
  projection; Bluetooth handles discovery/setup and some call/control
  functions. The current CarPlay live success remains on an F31 and Android
  Auto has no physical-car test.
- SSH-over-Bluetooth idea: a KISU-installed helper could start `sshd` once a
  PAN interface exists, but KISU cannot create the bearer. The image has
  `bnep`, `PANU` and `pan0` configuration plus a `synflood-pan` chain, but no
  BlueZ userland; the proprietary BSS stack owns the controller. The first
  gate is whether enabling phone Bluetooth tethering (or the car's normal HMI /
  coding) makes `pan0`/`bnep0` appear with an IPv4 address. If it does, a
  temporary interface-specific SSH test can follow; only then would KISU
  packaging be appropriate. No helper was written or installed.
- This was documentation-only work. No car, phone, network or USB action was
  performed, and the car remains in its previously recorded field-mode state.

## 2027-01-02 — Android Auto upstream refresh before the car test

- Rechecked the public GitHub state after P0 and before a physical AA session.
  `SirNumb/entrynav1-android-auto` main and `v0.1.1-alpha` are unchanged, with
  no new merged PR. Its open PR #3 reports fatal signals rather than adding
  it to the release. IDEmu main, CarPlay main, Tsherkin and the EN1
  reverse-engineering repository are also at the previously reviewed heads.
  Fork checks found no changed AA implementation or new physical-car result.
- New SirNumb AA issue #4 asks about a non-nav `130.008` IDEmu SWFL set
  (`0000225D` versus `0000225e`). The target's `130.026.001` environment uses
  the four-SWFL set already built and booted in P0, so this does not change
  the car test.
- New CarPlay issues #6 and #7 are an F46 non-nav owner offering tests and an
  F48 `130.006.007` owner reporting stock USB music/album-art behavior. Neither
  reports wired CarPlay, Android Auto or a new code change.
- BimmerSLO's current release is v1.7.8 (`3cdb04b4`), replacing v1.7.7. It
  adds a regular log and, when available, a Wireshark `pcapng` trace per
  unlock attempt. The v1.7.7 SSH-already-open confirmation and v1.7.6
  2,043-byte-node fix remain. This is EVFS/SSH tooling only; its open
  white-screen/boot-loop issue remains unresolved. The car remains in field
  mode, and restoring debug root is still a separate step from the AA test.
- `entrynav-tools` added an unsigned root-run HMI-plugin install engine
  (`b5b06ec`). It requires existing root, installs only HMI-plugin packages and
  has not been validated through a car reboot. It is not an AA installer and
  is excluded from the first `/tmp` AA session.
- The P1 binaries and kit are unchanged: all kit checksums verify and 26
  tests pass. This was a documentation-only review; no car, head unit, phone,
  network or USB action was performed. Details are in the
  [Android Auto upstream refresh](android-auto/entrynav1-android-auto-upstream-refresh-2027-01-02.md).
