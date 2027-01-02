# EntryNav1 app packaging and USB delivery

**Status date:** 2027-01-02. This is a design and implementation plan, not a
shipped app store, signed package format or service-bundle installer. The
car-side [`entrynav-appmgr`](https://github.com/GoelBiju/entrynav-tools/tree/main/appmgr)
is still experimental and currently handles unsigned HMI-plugin packages only.

The purpose of this track is to make the USB stick the ordinary delivery path
for small EntryNav1 applications and services. A user prepares a package on
their computer, inserts a FAT32 stick in the car, and the car installs it. The
normal path must not depend on ENET or a USB-Ethernet adapter. ENET/SSH remains
a development and recovery convenience.

## Why this is separate from USB root access

The KISU USB hook is a proven **root trigger**, not an application installer.
It waits for a stick and runs `en1-run.sh` from it as root. It has no package
format, no signature check, no install state and no per-application
uninstall/rollback.

The first plan therefore separates three layers:

1. the KISU hook installs, once, a small persistent installation mechanism and
   its restricted trigger;
2. the car-side installation engine validates and installs packages;
3. the host tool prepares packages and displays results.

Reusing the generic root hook as the permanent installer for every app would
turn a research/recovery channel into an unrestricted app-execution surface.
That is acceptable only for the explicitly staged Android Auto smoke test
below, not for the normal user path.

## Component ownership

| Component | Runs on | Home | Responsibility |
|---|---|---|---|
| Host GUI, app catalog and USB preparation | Owner's computer | Host-side USB application | Show available packages, select versions, fetch/verify release artifacts, write the USB package and trigger, read results. The host GUI stays here; it is not moved into the car-side tools repository. |
| Package format and car-side installer | Head unit | `entrynav-tools/appmgr` | Verify and install packages, maintain state, enable/start/stop/restart services, uninstall and report results. |
| Persistent USB trigger | Head unit | `entrynav-tools/appmgr` | Detect an app package on a stick and invoke appmgr. It is intentionally narrower than `en1-run.sh`. |
| Installed-apps UI | Head unit | `entrynav-tools` HMI plugin | List installed apps, versions and state; request a launch or removal through a narrow service. It does not download packages or copy files as root. |
| Application runtime | Head unit | Each app repository | Android Auto, CarPlay and other app daemons, libraries, HMI plugins, audio/video/input integration. |
| KISU root hook | Head unit | USB research track / host preparation | Bootstrap or recovery only. Its current removal does not by itself uninstall appmgr or its trigger. |

The host GUI stays with the host USB tool because that is where the existing
three lifecycle tasks, USB detection/staging/ejection, session storage,
progress display and result verification already live. A new host **Apps**
view should be a separate area rather than a fourth entry in the
safety-critical Install / Return to field mode / Uninstall set.

Appmgr stays in `entrynav-tools`. It runs as root on the head unit, is tied to
HMI plugin paths and service lifecycle, and should remain usable from SSH, a
car-side Apps page and the USB trigger. It should not become a module of the
host's USB transport. A dedicated `entrynav-appmgr` repository is not needed
at this size; split it later only if it gains its own daemon, signing system
or independent release cycle.

## Catalog, selection and package format

The host-side catalog and selection are a distribution concern. They belong
with the host application, which has the screen, network access and user's
attention. The car does not fetch source or release artifacts from GitHub.

The car-side contract stays appmgr's existing lightweight format:

```text
<package>/
  manifest       key=value; format 1 currently has id, version, kind, plugin
                 and restart. Service bundles will extend it with compatibility,
                 dependencies, service and restart declarations.
  files.tsv      mode, source, allowed destination
  payload/
```

The inspected base head-unit rootfs provides `sh`, `bash`, `awk` and `sed`;
no Python, `jq` or Node parser was found. The car-side manifest should
therefore remain shell-friendly key=value data rather than requiring JSON.
JSON is reasonable on the host for a release index or saved catalog. A single
package format is preferable to inventing a second per-app INI/JSON format;
extend appmgr's manifest when service bundles need more fields.

The host catalog would carry at least:

- app id, display name, version and description;
- supported firmware/HMI versions and architecture;
- dependencies or conflicts;
- release-artifact URL and SHA-256;
- owner signature or other trust metadata;
- licence and redistribution notes.

Packages should be built from pinned release artifacts, not arbitrary branch
heads. The host may download and verify them, or accept a locally supplied
package. The car verifies the package again before installation.

## Package kinds and privileges

Appmgr's current `kind=hmi-plugin` model covers a UI plugin under the two
existing target roots. That is enough to prove installation with the Dev Tools
plugin, but not enough for projection.

The next useful kind is a **service bundle**:

- binaries, private libraries and a declared entry point;
- optional HMI plugin `.so`, XML and manifest;
- systemd unit(s) and start/stop/restart policy;
- optional narrow device/udev rule, only through an explicit manifest
  capability and an allow-list;
- default configuration and licence files;
- declared dependencies, conflicts and service health check.

The package must not contain an arbitrary installer script. Installation
remains declarative; app-specific setup runs in the application's own service
after a locked-down start. Kernel modules, firmware and arbitrary system-file
writes are not part of this milestone and need a separate, explicit system
component policy if ever required.

Before broader distribution, signatures and per-file SHA-256 checks are
mandatory. Appmgr currently has neither. Upgrades, rollback and failure
recovery also need design: the current manager has no upgrade path, and its
backups are change-detection copies rather than rollback slots.

## Android Auto and CarPlay as packages

These are not single HMI-plugin packages; they are service bundles with
shared platform dependencies.

- **Projector core:** shared EntryNav1 audio routing, display ownership and
  iDrive input helpers.
- **Provider:** the CarPlay or Android Auto transport, authentication,
  decoders, audio/video and input integration, plus its HMI-facing component.

CarPlay's current live result is a short four-minute run; its working helper
sources and HMI bundle are not published. Android Auto has no physical-car
result yet. Packaging cannot fill either gap, and Apple MFi/authentication or
other licensing constraints remain separate gates.

The first app that appmgr can install and prove end to end should therefore
stay small: the existing Dev Tools HMI plugin, then a trivial persistent
service. A full projection stack is a later package kind, not the first test
of the installer.

## Prototype sequence

### 0. Staged Android Auto run through the hook

The first illustration is not an install. Using the existing Android Auto
test kit and the KISU hook:

1. put `en1_aa_hw` (and the software fallback only for a separate run),
   `en1_probe.sh`, and a small generic staging/launch script on a USB stick;
2. the hook copies the payload to `/tmp/aa-test` and starts the test with a
   bounded timeout;
3. remove the stick, connect the Android phone, and use ENET/SSH for
   development observation;
4. collect logs and the H.264 dump before cleaning `/tmp/aa-test`.

The first session leaves the HMI layer untouched and does not install a
service. Its sole question is whether physical USB AOA and the T20 NVOMX
decoder return frames. See the
[Android Auto first test plan](../docs/android-auto/entrynav1-android-auto-hardware-test-plan-2027-01-02.md).

### 1. Bootstrap appmgr and prove a persistent HMI plugin

Use the root hook once to place a release-pinned appmgr and its restricted
trigger in persistent storage. Install the Dev Tools package through appmgr,
restart the HMI and verify:

- the HMI loader accepts the persistent executable path;
- the plugin is still present after a full reboot;
- version/hash checks, install state and uninstall work;
- the trigger produces a result file and refuses malformed packages.

This is the gate that makes appmgr an installation mechanism rather than a
root-shell copy helper.

### 2. Add the host Apps view

With a tested package path, add a host **Apps** view that:

- reads a pinned catalog and shows compatibility/version information;
- downloads or accepts a local release package and verifies it;
- writes the appmgr package plus trigger to a FAT32 stick;
- explains that app installation is separate from the three lifecycle tasks;
- reads the result and reports the installed version.

The car still does not need network access. Only the host prepares the stick.

### 3. Add service bundles and the production trigger

Extend appmgr with signed service-bundle support, dependency handling,
service health/startup ordering, upgrade and rollback. The KISU hook remains
the one-time bootstrap/recovery path. Routine app delivery uses appmgr's own
narrow trigger.

The overall Uninstall/return-to-field lifecycle must then account for both
mechanisms. Removing the KISU hook alone does not remove an appmgr trigger or
installed applications.

### 4. Add a car-side Apps page

Once there is a stable appmgr service interface, an HMI plugin can show
installed apps, versions, status and launch/remove actions. It should only
display/control installed state. The current plugin path adds a Settings page,
not an arbitrary top-level main-menu tile; the UX should be designed around
that limitation. A generic Apps page is not required for the first USB
installation demonstration.

## Safety and validation gates

- Sign packages and verify hashes and compatibility before exposing this to
  non-technical users.
- Use allow-listed destinations and declarative behaviour; do not execute
  arbitrary install scripts from removable media.
- Do not let the HMI UI process directly extract or copy packages as root.
  Keep the installer in appmgr and expose only a narrow service interface.
- Validate service startup, HMI restart, clean exit, cold-boot persistence,
  rollback and uninstall on a restorable bench before daily use.
- Keep CarPlay/AA display, audio, input, camera-priority and recovery gates
  separate from installer success. A package can install correctly while the
  application remains unsafe or incomplete.
- Treat ENET/SSH during development as a debugging convenience, not part of
  the normal install path.

## Open questions

- Should the persistent appmgr trigger replace the generic hook for normal
  operation, and how are the two removed cleanly?
- Which signing keys and trust root are used, and how is a package revoked?
- What is the exact service-bundle manifest schema, health check and rollback
  policy?
- Can the HMI loader reliably use every required persistent path after a cold
  boot?
- Which HMI integration is available for projection apps without inventing a
  generic top-level app launcher?
- Which CarPlay/Android Auto components are redistributable, and under which
  licences?
- When is a separate app-index or appmgr repository justified? Not yet.

## Existing evidence and related records

- [USB delivery research](../usb-research/README.md) — KISU hook, root command
  channel, field-mode install and current limits.
- [entrynav-appmgr](https://github.com/GoelBiju/entrynav-tools/tree/main/appmgr)
  — current HMI-plugin package engine, validation rules and open integration
  points.
- [Android Auto research](../docs/android-auto/README.md) — P0 IDEmu result,
  prepared first physical test and remaining display/audio/input gates.
- [CarPlay research](../docs/carplay/README.md) — current live result,
  unpublished helper and safety/performance gaps.
- [First Android Auto car test](../docs/android-auto/entrynav1-android-auto-hardware-test-plan-2027-01-02.md)
  — staged decoder/USB baseline that does not install an app.
