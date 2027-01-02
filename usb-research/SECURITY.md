# Security and data handling

This repository contains research into a USB-delivered root file-write
primitive whose stock-state end-to-end chain is not yet proven. The following
rules apply to all contributions and test artifacts.

## Authorised testing only

Test only on a head unit you own or have explicit permission to modify. Use a
spare unit with a tested restore path where available. The owner has
explicitly authorised tests on the project car, which is the only available
unit; any such live result must state that it is not a restorable spare. Do
not use the techniques here on a vehicle you do not control.

## Do not publish private or destructive material

Never commit:

- root passwords, private keys, L3/L4 key material or coding-key files;
- VINs, serial numbers or raw vehicle backups;
- BMW proprietary firmware or downloaded update packages;
- raw DLT packets or logs that may contain vehicle identifiers;
- generated payloads intended for live use.

Avoid placing personal data in issues, pull requests or screenshots. Use
GitHub security advisories or contact the maintainers privately for a
security-sensitive result.

## Test data

Use synthetic or officially published packages for format work where
possible. Keep any required proprietary sample outside Git and record only
its hash and the relevant structural facts.

## Test discipline

- Start with a clean USB stick and unmodified inputs.
- Use isolated emulators for malformed archives.
- On hardware, prove a harmless marker before targeting any state file.
- Stop if a test would modify update/recovery state, boot code or coding on a
  unit without a proven restore.

## Disclosure

The repository is public with a demonstrated root-level write of an existing
file on the project car, while the stock-state transition and a no-cable shell
remain unproven. Public write-ups should include the exact evidence grade,
reproduction steps and safety limitations. Do not describe a proposed chain as
a working exploit until it has been demonstrated from a stock state.
