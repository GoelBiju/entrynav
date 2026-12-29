# Attack-vector assessment

**Date:** 2026-12-29  
**Status:** hypotheses and evidence only; no exploit has been developed or run on a vehicle.

The candidates discussed in the community are not one chain. They divide into a
kernel filesystem bug, userspace media-parser bugs, network-service bugs, the
KISU update/recovery trust boundary, and invasive hardware access. The right
next step differs for each.

## Summary

| Candidate | Evidence so far | Main uncertainty | Priority |
|---|---|---|---|
| Crafted HFS+ image → kernel bug | Upstream Linux 3.1.10 has unchecked HFS+ catalog record lengths (CVE-2012-2319); EntryNav reports kernel 3.1.10-WR3.0.2ax | Whether the vendor kernel backported the 2012 fix; whether HFS+ auto-mounts and enumerates reliably; exploit development on ARM32 | **Highest known-CVE candidate** |
| KISU recovery/update staging | Official 110-branch `post_inst.scr` copies named files from `/aufs/kisu/install_area/` into system paths as root | How attacker files enter staging; what recovery executes and what is signed | **Highest design-flaw candidate; bench only** |
| DLT on TCP 3490 in field-hybrid | Old GENIVI DLT daemon; unauthenticated control channel; historical memory-safety CVEs | Does TRACE=01 bind it on `usbDLink0`? Is any bug remotely triggerable in the exact build? | Recon first; exploit uncertain |
| Speech/DSI or 3804/3806 services | Firewall permits them once an interface exists; root/DSI symbols are present in the stack | Whether they bind to the USB-Ethernet interface; protocol and ownership unknown | High if live-open |
| MP3/MP4/TagLib/GStreamer parsing | Media stack includes old TagLib, Tracker extractor and GStreamer 0.10 components | Exact bug, automatic trigger path, process privileges | Broad fuzzing track, no named exploit yet |
| Card-edge UART + cracked password | Tegra UART/USB0/JTAG cross the daughterboard edge; password may match a login | No public pinout; exact branch/password must match | Hardware fallback |
| F028/L5 or a hidden CAFD debug switch | No offline signing key; no CAFD debug flag | Only genuine BMW online authority could test residual F028 path | Not a productive owner route |

## 1. HFS+ filesystem bug: the strongest known-CVE candidate

### What is verified

The public EntryNav analysis reports a running ARM Linux kernel string of
`3.1.10-WR3.0.2ax_standard`. That evidence is from inspected 130.x material; the
owner's exact 110.x/130.x APPKERN still has to be read.

CVE-2012-2319 describes multiple buffer overflows in the Linux HFS+ driver before
3.3.5 caused by a crafted HFS+ filesystem. The fix commit
`6f24f892871acc47b40dd594c63606a17c714f77` adds length checks before copying an
on-disk catalog record into a fixed-size stack object:

- `hfsplus_readdir()` in `fs/hfsplus/dir.c` called
  `hfs_bnode_read(fd.bnode, &entry, fd.entryoffset, fd.entrylength)` without
  checking that `fd.entrylength` fit `entry`.
- `hfsplus_rename_cat()` in `fs/hfsplus/catalog.c` had the same pattern with
  `src_fd.entrylength`.
- The fix rejects `entrylength > sizeof(entry)` or a negative value.

The upstream Linux **v3.1.10** source was checked directly and both bounds checks
are absent. An ARM kernel based on vanilla 3.1.10 is therefore in the affected
lineage. Wind River's `-WR3.0.2ax_standard` vendor branch may have backported
the fix or other hardening; that must be checked in the actual APPKERN container,
not assumed from the version string.

### Exploit hypothesis

1. A crafted HFS+ filesystem image is written to a USB mass-storage device.
2. EntryNav's media/automount stack mounts it. The reported white-screen
   experiment suggests this surface is reachable, but the exact trigger is not
   yet documented.
3. A directory enumeration by the automounter, media scanner, Tracker indexer
   or similar service reaches `hfsplus_readdir()` with an attacker-controlled
   catalog `entrylength`.
4. The oversized on-disk record is copied over a kernel stack object. That may
   crash/hang the unit (white screen/watchdog), or, with a carefully sized and
   structured record, overwrite a return address or other control data.
5. On the old ARM32 kernel, a ROP chain could potentially pivot to root. This is
   a kernel exploit project requiring the exact kernel image, configuration,
   KASLR/canary/NX state, symbol offsets and heap/stack grooming. No public
   exploit code for this CVE was found in the sources reviewed.

This is attractive because it needs no F028, no SSH and no working password.
It is also the kind of bug that can look like an unexplained UI freeze at first.

### Workqueue caveat

The later HFS+ workqueue use-after-free fixed by commit
`66072c29328717072fd84aaff3e070e3f008ba77` in 2018 is a different bug: it relies
on `sbi->sync_work`, which is not in the vanilla 3.1 HFS+ driver. Do not assume
the 2018 workqueue bug applies to EntryNav merely because the symptom appeared
during a "workqueue test." If Wind River backported the newer sync work code,
check that code directly; otherwise focus on the older unchecked-length bug.

### Experiments that distinguish the layers

- Use a benign file and the same file on FAT32 vs HFS+. If FAT32 does not crash,
  the filesystem is implicated.
- Mount an empty benign HFS+ image, then a malformed one, without playing media.
  If merely mounting or listing crashes, focus on the kernel filesystem path.
- Put a malformed `.mp3`/`.mp4` on FAT32. If only the media file crashes, the
  parser is implicated rather than HFS+.
- Capture serial/UART or persistent kernel logs during the failure. A stack
  trace through `hfs_bnode_read`/`hfsplus_readdir` would be decisive.

All such tests should use a read-only image and a spare unit. A daily driver can
hang and require recovery even when the bug is "only" a crash.

## 2. MP3/MP4 and media parsers: broad userspace surface

The official 110-branch update contains a substantial old media stack:

- `vmostMMP` imports TagLib and contains `extractTaglibMetadata` references.
- The Tracker extractor includes `libextract-mp3.so`.
- GStreamer 0.10 libraries/plugins, including typefind, audio parsers and an
  OMX H.264 decoder, are present.
- The user-facing USB port is a host port that reads media sticks, so this
  surface is intentionally exposed to an owner-supplied stick.

TagLib, GStreamer demuxers and metadata/thumbnail extractors parse
attacker-controlled files automatically or during indexing. Historical
memory-safety bugs exist in such libraries, and old release notes mention
crashes on corrupted MP4 files. That is a reason to test the exact pinned
libraries, not proof of an exploitable bug here.

Two facts decide whether a media-parser bug is useful:

1. **Automatic reachability:** does insertion of the stick alone trigger the
   parser through Tracker/media indexing, or must the file be played/selected?
2. **Privilege:** does the parsing process run as root? If it is unprivileged,
   a memory-corruption bug may still give a foothold but needs a second step.

The right method is to determine the exact library versions and process
privileges from the matching rootfs, then fuzz a local emulated/ARM build under
ASan with a crash-to-exploit goal. This is a broader and less directed track
than the known HFS+ bug.

## 3. DLT and the direct-Ethernet services

Field-hybrid mode is expected to load the ASIX adapter and expose a direct HU
interface at `192.168.0.2/24`. The permitted TCP targets include 3490, 3804 and
3806, plus interface-agnostic chains such as speech 48925. Binding is unverified
until the DUB-E100 test.

### DLT on 3490

The 110-branch license metadata includes GENIVI DLT daemon and DLT system
components, so this is an old 2.x-era stack. DLT is unauthenticated and supports
control requests. The immediate value is information disclosure:

- daemon/software version;
- buffered startup logs;
- component names, paths and service state.

CVE-2020-36244 is a heap overflow in old dlt-daemon versions prior to 2.18.6.
CISA describes it as remotely exploitable, but the original issue #265 describes
the overflow in the client ring-buffer path reached by a connected local DLT
producer and daemon state changes. A TCP client is normally a consumer/control
peer, not a producer. Whether an unauthenticated TCP peer can force the daemon
into that buffered path with attacker-controlled data is not established.

Therefore DLT is currently a **recon and local-fuzzing target**, not a proven
remote exploit. Capture logs/version first, then reproduce with the exact daemon
or closest public version under ASan against TCP control-message input.

### 3804, 3806 and 48925

`3804` and `3806` have no public identity yet. `48925` was associated with the
speech-input chain and Harman/DSI-style component code. The presence of DSI
symbols, a TCP export helper or `CHBJobExecutor::execute` in the binary stack is
not evidence that an unauthenticated request can reach `system()`. First prove
the port is bound, then identify the owning process and protocol from exact
rootfs. If a root service accepts structured requests, this may be more
worthwhile than DLT.

## 4. KISU update/recovery: design-flaw hypothesis

This remains the highest-payoff non-hardware lead that could bypass signing
entirely if a trust-boundary mistake exists.

Concrete observation from the official 110-branch boot-config package:
`post_inst.scr` selects files with
`find /aufs/kisu/install_area -type f -name ...` and copies them into `/bin` and
`/lib/systemd/system` as root. The named files include `earlystarter`, systemd
units and a script.

Attack hypotheses to test against the exact update binaries:

- **Recovery script execution:** does `kisurecovery` execute scripts or binaries
  from `install_area`/`active_area` after an unsigned or partially verified
  recovery path? If filenames reach a shell, quoting/metacharacter behaviour
  matters.
- **Staging replacement:** can a crafted archive, symlink, filename or failed
  update leave a malicious same-named file in `install_area` that
  `post_inst.scr` later copies into a privileged location?
- **Extraction before verification:** are any tar/XML/UBI/LZMA parsers exposed to
  user-supplied input before signature verification? Are payload hashes checked
  separately from the manifest?

A public commenter claimed an exploit over USB and an emulator with UI hooks,
but did not publish the mechanism. It is an unverified lead. The 110-branch
`earlystarter` analysed here contains a dormant USB-recovery helper that would
launch `sshd -D`, but that helper has no caller in this build. Do not base a
plan on a latent routine being reachable.

This route must be developed offline and tested on a spare unit or after a
proven full restore. A failed update on the daily car is the largest brick risk
among the software paths.

## 5. Hardware, RCM and the password

- The Tegra's UARTs, JTAG and device USB are on the card-edge side. A UART login
  prompt, if present, would let the owner test the cracked root credential. This
  may be the shortest practical path for someone comfortable probing the module,
  but there is no public pinout.
- T20 support for the classic public Fusée Gelée exploit is not established;
  the T20 tool path in `fusee-launcher-new` is not a pre-shell bootstrap. Treat
  RCM as an open hardware investigation, not a known exploit.
- The root password is a post-entry credential. It does not create an entry
  path and must be checked against the exact target shadow.

## Recommended order

1. Read the owner's exact SVK and run the TRACE=01 direct-Ethernet probe.
2. Extract the matching APPKERN and HFS+ module/configuration. Check the
   CVE-2012-2319 bounds checks and whether HFS+ auto-mount/enumeration is
   reachable. This is now the clearest known-vulnerability candidate.
3. Reverse the exact KISU recovery/install binaries and determine whether the
   staging boundary is attacker-reachable. Keep any test on a spare unit.
4. If the network surface is real, fingerprint DLT and the other bound services;
   develop only against local replicas.
5. Treat MP3/MP4 parser bugs as a fuzzing programme after exact library versions
   and process privileges are known.
6. Leave card-edge UART/RCM as the invasive fallback.
