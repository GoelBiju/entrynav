# Security and data handling

This implementation intentionally contains no:

- L3 or L4 private key material;
- coding/NCD private keys or a `coding_keys.json`;
- the vehicle root SSH password;
- VINs, vehicle coding backups or raw captures;
- BMW firmware / SWFL / UBI / UBIFS images;
- private SSH host keys.

The root password is never embedded. It is read from
`ENTRYNAV_ROOT_PASSWORD`, then `ENTRYNAV1_SSH_PASSWORD`, then an optional
`--password-file`, or entered with `getpass`. PuTTY receives it with its `-pw`
option, which means a local process-list viewer can see it while a command is
running. Run the tools on a single-user bench host or use a local PuTTY
session/setup that does not expose the password in process arguments if that is
unacceptable.

SSH host keys are scanned with `ssh-keyscan`, fingerprinted with `ssh-keygen`
and pinned for that SSH session. Pass a known `--hostkey SHA256:...` to avoid
trust-on-first-use. The second SSH session after a reset reuses the first
session's fingerprint. A changed host key should be investigated rather than
blindly accepted.

The 130.x root credential has been posted publicly in the
[XanderSDK33 issue thread](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/1).
It is not reproduced here. Once debug mode and `sshd` are enabled, treat the
login as publicly known and keep the unit on an isolated bench link. Restore
or disable the persistent debug switch after research.

Coding backups contain VIN-coded NCD/CPS and `/coding` files. Keep them in
ignored/private storage, transfer them only for the same vehicle, and do not
attach them to issues. `F31_CODING_KEYS` and `--l3-key` must point outside the
repository. The `.gitignore` here is only a backstop; check diffs before every
commit.

The local work directories, passwords, keys, firmware, backups, `__pycache__`,
known-host files and logs are ignored. The research
repository separately ignores live vehicle captures and private evidence under
`reports/private/`.

Risks of using the tools:

- A raw EVFS flash is boot-critical and has no validated full brick-recovery
  chain for this project.
- The flash overwrites vehicle-specific NCD/CPS and `/coding`; without a
  pre-flash backup the vehicle loses configuration and features.
- Residual flash/CommunicationControl state can keep the display dark until
  cleaned up.
- Debug mode enables a legacy SSH daemon and a publicly known root credential.
- This implementation follows BimmerSLO v1.0.0's `a44b39…` image for
  130.026.001. The second developer's different `2e575f98…` variant remains
  documented in the research repository but is not used by this online flow.
- No tool here signs a SWFL or replaces F028/L5 authorisation, and none is
  affiliated with BMW or Magneti Marelli.
