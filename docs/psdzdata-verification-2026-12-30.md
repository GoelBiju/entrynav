# PSdZData v4.63.11 verification and offline EVFS rebuild

**Date:** 2026-12-30  
**Source:** `F30-EntryNav1-PSdZData-v4.63.11`, a selective F30 EntryNav1 subset of
the v4.63.11 data set. It contains the EntryNav1 SWEs plus `psdzdata/security`,
not a complete global PSdZData tree.  
**Scope:** offline analysis only. Nothing was flashed or executed on a vehicle.

## Verified matches

- `swe/swfl/swfl_00002465.bin.130_026_001` exists at 30,223,722 bytes and has
  SHA-256
  `6ed24c4891b730de4e983c248d303c4372e6995e2afb43524f2f000cae233eb7`.
  This matches the developer's stock EVFS hash exactly.
- The SWFL wrapper is an 8-byte ASCII size header `48758784`, a
  30,223,318-byte LZMA-alone stream and a 396-byte SWE descriptor. The LZMA
  header uses properties `0x5d`, dictionary `0x800000`, known uncompressed size
  `48,758,784`; it decodes to a 48,758,784-byte UBI image with SHA-256
  `ea4edd7074745562469c4f5cd01464978afb049da6b68a18be80f865a11dc30b`.
- The UBI contains one dynamic volume, `ev_fs`: 372 PEBs total, 370 data LEBs,
  PEB size 131,072 and LEB size 126,976.
- `bin/debug_mode_manager-3.9.0` extracted from the stock UBIFS is 29,052
  bytes with SHA-256
  `85d94a165fa624a454a3de3e322c904ba3724e4cfba3a977825c4035ba609fc4`,
  matching the developer's stock manager. Its ELF is 32-bit little-endian ARM.
- The FIS database `/etc/fis/db/00003A.xml` contains the manager record:
  uid 0, gid 2002, mode `104750` (octal; setuid-root `-rwsr-x---`), action
  `/usr/sbin/default_action`, hash `S/Yw3t6axSxIwBGR9B7DmA==`. That hash decodes
  to the 16-byte MD5 of the stock manager (`4bf630dede9ac52c48c01191f41ec398`).
- The reported `check_debug_mode` bytes are present at file offset `0x2C20`
  (ELF virtual address `0xAC20`):
  `f0 4f 2d e9 95 de 4d e2`. Replacing the first eight bytes with
  `00 00 a0 e3 1e ff 2f e1` (`mov r0,#0; bx lr`) gives a 29,052-byte manager
  with SHA-256
  `0ed3d47b0b122ec6f271d3d07132130d5f6bb914bc630bcd943b6fc14b33a8c0`,
  matching the developer's patched temporary binary exactly.

These checks independently confirm the relevant EVFS/debug-manager build
matches the successful unit. Our separate 130.026.001 baseline also matches
HWEL/BTLD/CAFD/EVFS/AFS/APPKERN and all 18 SWFL versions.

## Offline image rebuild

The target UBIFS data node was located independently:

- UBIFS logical offset 45,847,048; LEB 361, intra-LEB offset 8,712.
- Physical UBI PEB 363 (VID header lnum 361), UBI data offset 4,096; the UBI
  image file offset of the node is 47,591,944.
- Stock data node: LZO-compressed, 4,096-byte plaintext, compressed length
  1,995, node length 2,043.
- The target function lies at byte 3,104 of the manager's third 4 KiB block.

The correct UBIFS node header layout has `len` at offset 16 (not 12). The
rebuilt node uses the new length 2,046, a 1,998-byte LZO stream from
`python-lzo` level 9, recomputed UBIFS CRC (`~crc32(node[8:len], 0)`) and zero
padding to the same 2,048-byte stride. `ubireader_extract_files` on the
resulting UBI extracts `debug_mode_manager-3.9.0` with SHA-256
`0ed3d47b…3a8c0`. That is the main functional validation of the file patch.

Our patched **UBIFS** SHA-256 is
`80638f9724246c6370f7c592d98f9c5521ea3576a5b5af069b4823904d81bbcc`;
our patched **UBI** SHA-256 is
`4f1099351874c37cb7e9dddf4052f024be9e9b1c00123d90658d9fe5d6d19f87`.
These do not match the developer's reported patched-UBIFS (`e47321dd…`) and
patched-UBI (`7c9bf5c6…`) hashes. The cause is not yet established; it may be a
different LZO compressor build, byte layout or rebuild pass. The resulting
image extracts the exact expected patched binary, but the developer's
intermediate hashes should not be treated as independently reproduced.

A candidate full SWFL was also built at the original 30,223,722-byte size by
recompressing the patched UBI with LZMA-only preset 6 (same properties and
dictionary), setting the known uncompressed size, zero-padding the fixed
stream slot by 472 bytes and preserving the original 396-byte SWE descriptor.
The streaming LZMA decoder reaches end-of-stream and reports the padded bytes
as unused; the decoded bytes equal our patched UBI. Its SHA-256 is
`7cb624db985a0416e5e2f663893ef8df793beda9be0b4366e5415f1980c6bad9`,
which differs from the developer's reported patched-SWFL hash (`a44b39fb…`).
The final image has **not** been booted on hardware. Treat it as an independent
bench candidate, not as the developer's byte-identical image.

The builder is [tools/evfs_patch_builder.py](../tools/evfs_patch_builder.py).
It refuses a stock SWFL whose size/hash differ, verifies the stock node and
patch location, and prints the expected extracted-manager hash. It needs
`python-lzo`; the rebuild was tested against this exact stock SWFL. The
resulting hashes are recorded above.

## L3 key extraction and validation

**Resolved:** the owner supplied the already-derived `l3_00001ABA.py` privately
after this verification pass. The developer client's captured-response
self-test reports `OK`, and an independent calculation reproduced the captured
signature hash. The key is RSA-1024 with `e=3`, `L3_MODLEN=128` bytes and a
134-byte `27 12` response. The key file is stored only in ignored private
storage with restricted permissions; it is not in Git or this document. Because
the derived key is available, the two E-Sys logo images are no longer needed
for our extraction.

The PSdZData security folder contains the files used by the public
[l3-extractor-gui](https://github.com/anauv/l3-extractor-gui) flow:

- `sec_auth_l3.xml` — contains the `btld-00001ABA-00.00.00` entry with
  `BMWSigVerify`/`md5` key data.
- `sec_security.lic` — PKCS#12-encrypted TLD private key.
- `sec_keyreference.xml` — RSA-encrypted session-key references.

For reference, deriving the L3 key from scratch would also require two E-Sys
resource images,
`bmw_logo.png` and `bmw_mini_logo.png`, extracted from E-Sys `resource.jar`.
They are not present in this PSdZData subset and were not present elsewhere on
the machine at the time of checking. The developer's evidence archive also
omitted them. Without those logo images (or the supplied derived key), the L3
private key could not be recovered from our PSdZData alone with the reviewed
public tool.

### Why the logo images are cryptographically necessary

The PSdZData security files do not contain the L3 key in plaintext:

1. `sec_security.lic` contains a base64 PKCS#12 archive holding the E-Sys/TLD
   private key, encrypted under a passphrase.
2. E-Sys does not store that passphrase as a normal text config. The exact
   `bmw_logo.png` and `bmw_mini_logo.png` images carry encrypted data in the
   low bits of their RGB pixels. In the reviewed extractor, the logo image
   yields an AES-encrypted XML block and the mini logo yields the AES key used
   to decrypt it. The resulting XML contains the passphrase.
3. `SHA1(passphrase)` (uppercase hex) is used as the PKCS#12 password. Opening
   the PKCS#12 gives the TLD private key.
4. That TLD private key RSA-decrypts the `refKey_AS_L3_*` session-key data in
   `sec_keyreference.xml`.
5. The recovered AES session key decrypts the `keyData` for
   `btld-00001ABA-00.00.00` in `sec_auth_l3.xml`. The plaintext DER is the
   BTLD `00001ABA` RSA private key (`L3_N`, `L3_D`, `L3_E`, `L3_MODLEN`).

In other words, the two images are E-Sys's obfuscated keystore unlock material,
not generic BMW artwork. The car never reads them and they are not needed for
the EVFS patch or flash. Ordinary BMW logo images copied from the web will not
work, because the exact pixel contents encode the encrypted passphrase/key.
If the passphrase/PKCS#12 password or the already-derived L3 key is available,
the logo images are no longer needed for this extraction.

The supplied key is the **BTLD 00001ABA L3 programming key**, not the L5/F028
debug key. It is sensitive and has not been committed or posted publicly.
If the key ever needs to be re-derived, the two logo images from a licensed
E-Sys `resource.jar` would provide that path.

## What remains

1. Bench-test the independent EVFS candidate (or rebuild with a validated
   toolchain) on a spare unit with a stock-image restore path.
2. Decide whether to reflash the stock EVFS after the stable switch phase to
   restore SWE/CheckMemory container integrity while retaining `/var`.
3. Confirm cold-power-loss persistence and F15A acceptance on our own unit.
4. Do not flash the daily car until the bench boot and restore are proven.
