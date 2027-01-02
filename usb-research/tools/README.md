# Tools

## `build_kisu_overwrite.py`

Builds a PAX tar named as an `UPDxxxxx.bin` package and shaped for the KISU
SWIP-signature-stage extraction bug documented in
[the root file-write report](../docs/kisu-root-file-write-2027-01-01.md).

```sh
python3 tools/build_kisu_overwrite.py \
  --target /var/tmp/example-existing-file \
  --payload-hex 414243 \
  --output UPD99996.bin
```

The target path must already exist on the authorized test unit and be writable
by KISU. The tool only implements existing-file replacement; it does not create
an installable signed update, and KISU will abort after extraction.

## `find_hu.py`

The head unit's link-local address changes between sessions. This read-only
helper sends the ENET UDP 6811 identification request, discards the vehicle
identity payload, and asks HU address `0x63` for DID `172A` through the gateway
on HSFZ TCP 6801. It prints only the local source, gateway and current HU IP:

```sh
python3 tools/find_hu.py --local-ip <local-enet-ip>
```

It runs no programming session and does not open SSH. Use it to discover the
`--host` value for `hu_ssh.py` after a vehicle reboot or ENET reconnect.

## `hu_ssh.py`

A thin, credential-free wrapper around PuTTY's `plink` for read-only or
explicitly authorised commands on an EntryNav1 head unit.

### Requirements

- Python 3.9 or newer
- PuTTY `plink` with `-pwfile` support (tested with 0.81)
- A head-unit SSH endpoint whose host-key SHA-256 fingerprint is already known

Modern OpenSSH may reject the target's `ssh-rsa`/`ssh-dss` host-key offer.
`plink` 0.81 still negotiates the old algorithms.

### Authentication input

The password is never stored in this repository and is not passed as a
command-line argument. It is resolved from:

1. `ENTRYNAV_SSH_PASSWORD`, or
2. `ENTRYNAV_ROOT_PASSWORD`, or
3. the `[ssh] password` value in a private INI file supplied with `--ini`.

It is written to a private temporary file and passed to `plink -pwfile`; the
file is removed after the command exits.

The host key is required through one of:

- `--hostkey SHA256:...`
- `ENTRYNAV_SSH_HOSTKEY`
- the `[ssh] hostkey_sha256` value in the INI

The username comes from `--user`, the INI's `[ssh] username`, or defaults to
`root`. The head-unit address is always explicit through `--host`; there is no
built-in lab endpoint.

### Example

```sh
python3 tools/hu_ssh.py \
  --ini /path/to/private/entrynav1.ini \
  --host <head-unit-ip> \
  --hostkey SHA256:<fingerprint> \
  'id; uname -a'
```

Or with a password environment variable:

```sh
ENTRYNAV_SSH_PASSWORD='<private root credential>' \
  python3 tools/hu_ssh.py \
    --host <head-unit-ip> --hostkey SHA256:<fingerprint> \
    'cat /var/opt/firewall/switch | hexdump -C'
```

Keep the password out of shell history and shared logs.

### Safety

This helper does not restrict the remote command. Use it for the read-only
checks described in the repository or for an explicitly reviewed bench
procedure. Do not use an unverified host key, do not run an unreviewed exploit
payload through it and do not leave debug SSH exposed on an untrusted network.

## `inspect_upd.py`

Read-only offline validator for an official `UPD*.bin` package. It parses the
tar members and the SWIP XML in memory, never extracts files, and prints:

- the package SHA-256 and tar member counts (`--json` includes the full member
  inventory);
- the SWIP canonical name derived from `swipIdent`;
- the XMLDSig and `ctrlcommand` presence flags; and
- the SWUP manifest/member mapping and each Base64 `HashValue` against the
  member SHA-256.

```sh
python3 tools/inspect_upd.py /path/to/UPD07032.bin
python3 tools/inspect_upd.py /path/to/UPD07032.bin --json
```

It requires Python 3.9 or newer and uses only the standard library. The
human-readable output does not print VIN fields, `vinallow`, manifest
descriptions, signature values or payload bytes. Keep the package itself
outside the repository.
