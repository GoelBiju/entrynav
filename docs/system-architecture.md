# EntryNav1 software architecture — live-root overview

This document describes how the Magneti Marelli `HU_ENTRYNAV` software is laid
out, based on read-only inspection of the owner's `130.026.001` car on
2027-01-01. It is a map of observed components, not a substitute for the
vendor source or a complete reverse engineering of every binary.

The system is a Wind River Linux appliance with systemd, D-Bus, a MOST
middleware stack, a HARMAN/Magnet Marelli service framework, a navigation
suite, speech services and a custom HMI stack. Many components run as root,
while navigation and some media/connectivity components use service accounts.

## 1. Platform

| Layer | Observed on this unit |
|---|---|
| Compute | NVIDIA Tegra 2/T20 family VCM; ARMv7 dual-core Cortex-A9-class CPU; hardware string `p852`; kernel command line `tegraid=20.1.4.0.0` |
| RAM | 1 GB nominal; 859,632 kB reported by `/proc/meminfo` |
| Kernel | Linux `3.1.10-WR3.0.2ax_standard` |
| Init | systemd; PID 1 starts with `systemd.unit=start.target` |
| C library/userland | Wind River Linux, glibc 2.15, BusyBox 1.18.4 tools |
| Display | X server plus `LayerManagerService`, 800×480, and `HmiMain3D` |
| Logging | GENIVI DLT daemon `2.9.0`, DLT system adapter, log and trace storage |
| Remote access | OpenSSH 5.2 (`sshd`) only when debug mode is enabled |
| Main IPC | system D-Bus, vMOST, HARMAN service broker/DSI and several Unix/TCP channels |
| Update | KISU software agent/manager with signed SWUP packages |

The platform is old by design: it combines a 3.1 kernel with predominantly
2015-era binaries and a 2019-era build. `PKEXEC`, polkit and several setuid
helpers are present, but the service architecture is not a standard desktop
Linux installation.

Live `/proc/config.gz` and sysctl inspection confirms weak kernel hardening:
no compiler stack protector, `CONFIG_STRICT_DEVMEM` unset, `CONFIG_DEVKMEM`
enabled, unrestricted `kptr_restrict`/`dmesg_restrict`, and no visible
SELinux/AppArmor LSM interface. This lowers the cost of post-exploitation
reliability and information disclosure; it does not itself provide a remote
entry primitive.

## 2. Storage and boot layout

### NAND firmware areas

The kernel command line contains the NAND partition layout:

```text
mtdparts=tegra_nand:128K@50304K(env),128K@51072K(fact),
76800K@51840K(ev_fs),395648K@128640K(app)
```

| MTD | Name | Size | Role |
|---|---|---:|---|
| `mtd0` | `env` | 128 KiB | boot environment |
| `mtd1` | `fact` | 128 KiB | factory data |
| `mtd2` | `ev_fs` | 75 MiB | UBI device `ubi0`, volume `ev_fs`; root filesystem and early firmware |
| `mtd3` | `app` | 386 MiB | UBI device `ubi1`, volume `app_fs`; AppFS mounted at `/opt` |

The live root filesystem was `ubi0:ev_fs` mounted read-write. The AppFS was
read-only UBIFS. The EVFS SWFL contains the early filesystem and
`debug_mode_manager` used by the EVFS route.

### eMMC partitions

The eMMC is approximately 31.8 GB. Its MBR lists:

| Partition | Size | Live mount / role |
|---|---:|---|
| `mmcblk0p1` | 869,400 KiB | `/var`; ext4, read-write, commit interval 21600; debug switch and service state |
| `mmcblk0p2` | 36,896 KiB | `/home`; ext4, read-only in this state |
| `mmcblk0p3` | 2,897,952 KiB | `/mnt/loopback`; ext4, read-only; backing files for read-only loop images |
| `mmcblk0p4` | one sector | extended partition table entry (MBR container, not a filesystem) |
| `mmcblk0p5` | 407,576 KiB | `/aufs/kisu`; ext4, read-only KISU staging partition |
| `mmcblk0p6` | 422,936 KiB | `/optmmc`; ext4, read-only; supplies `/optmmc/nav`, `hbshare`, `dtuner` and related trees |
| `mmcblk0p7` | 25,686,040 KiB | `/mnt/data/nav`; ext4, read-only navigation data |
| `mmcblk0boot0/1` | 8 MiB each | eMMC boot areas; contents not interpreted here |

The live `/mnt` view also had read-only loop mounts for:

- `/mnt/data/share/speech` and `/mnt/data/share/speechnav` (squashfs);
- `/mnt/data/share/misc` (iso9660);
- `/mnt/data/share/iba` (squashfs);
- `/var/opt/nav/db/sds` (iso9660).

The `/opt` tree is the AppFS but contains symlinks into the read-only eMMC
tree, for example `/opt/nav -> ../optmmc/nav` and
`/opt/hbshare -> ../optmmc/hbshare`.

### Device identities and persisted state

- `/var` is the principal writable data partition.
- `/coding` is a root-filesystem directory with the six vehicle-coding files
  and `default`/`MMFactory` subdirectories.
- KISU's runtime state is under `/var/opt/kisu`; its internal update partition
  is `/aufs/kisu`.
- The debug switch is `/var/opt/firewall/switch`; debug mode uses `04 86`.
- The stock debug manager is `/bin/debug_mode_manager-3.9.0` (setuid root,
  group `udsdiag`).

The private backup phase captured and verified `mtd0`/`mtd1` (including
separate data-only and OOB-only captures), the eMMC header and boot areas,
`/var` and `/home`. Most of the system volumes, the root filesystem and the
AppFS NAND areas were still pending when the owner left the car. This is a
data backup, not a tested recovery image.

## 3. Boot, lifecycle and state management

The appliance is not a set of independent daemons. Three control layers are
visible:

1. **systemd** starts the platform units and their dependencies.
2. **PSM** (`psmd`, `psm-link`, D-Bus names under `com.windriver.PSM*`) manages
   the vehicle/head-unit lifecycle and exposes state-transition interfaces to
   applications.
3. **Vendor middleware** (vMOST, the HARMAN service broker, D-Bus and local
   adapters) connects the UI, audio, connectivity, speech and vehicle events.

`bootwart-daemon`, `vtm-client`, `timemanager` and `hwvid` are part of this
platform layer. On shutdown/restart, PSM coordinates services rather than
simply terminating them.

The firewall mode is a separate state machine:

- `field` is the production profile;
- `field-hybrid` is selected by CAFD TRACE and opens tracing/diagnostic
  services;
- `debug` opens SSH, DLT and the wider debug network profile.

The persistent switch under `/var/opt/firewall/switch` selects debug at boot
when paired with the stock debug manager. This is why the EVFS change can be
temporary while the debug effect remains after the stock manager is restored.

## 4. Major software domains

### System and platform services

Observed processes include `systemd`, `udev`, `mountmanager`, `psmd`,
`psm-link`, `bootwart-daemon`, `hwvid`, `codingappstub`, `SVKManager`,
`timemanager`, `cleanup-service`, `datashredder` and `fisd`. They own mode
handling, mounts, coding/inventory data, lifecycle events and cleanup.

The `coding` and `udsdiag` groups bridge UI/PIA/vehicle diagnostics to coding
and VIN/SVK data. `svkmanager` and D-Bus `com.magnetimarelli.EntryNav.SWT`
also expose inventory/software-state functions.

### HMI and display

The display stack is:

```text
X server
  → LayerManagerService (800×480, FBlock/layer management)
    → HmiMain3D (IBA graphics)
    → HMI service and related browser/announcement components
```

`HmiMain3D` ran as root and exposed a localhost TCP port 4004 in the observed
state. `HmiMain3D` loads an IBA file from `/mnt/data/share/iba`. The HMI unit
depends on the coding/settings providers and the HARMAN/PIA middleware; it is
not the owner of vehicle coding or navigation logic.

### Navigation

The navigation suite is a separate application cluster running mostly as
`nav`:

```text
NavigationOnOff
NavigationEngine
NavigationMapViewer
NavigationGuidanceViewer
NavigationDestinationInput
NavigationTrafficInfo
NavigationWeatherInfoBmwOnline
NavigationHybridDBProvider
NavigationPositioning
NavEntryController
GPSServer.exe
```

Map data is on the large read-only eMMC partition `p7`, with speech/navigation
assets on loop-mounted images. The navigation processes use vMOST-ish
`--tp=` transport configuration and DLT application IDs.

### Speech

The speech stack contains:

- `natp` (`/opt/speech/natp/bin/natp`), a root process using
  `natp_nav.cfg`;
- `NATPAdapter`, root;
- `Speech`, root;
- `servicebroker`, root, on TCP 3744/3746;
- `HBSpeech`/`HBNATP_nav` service units.

It is a Nuance-style in-vehicle speech component integrated with the HARMAN
service broker/DSI. It is not the same thing as KISU or the debug shell.

### Connectivity and media

`ceconn` is the USB/media/phone connector. It runs as root with
`CAP_SYS_ADMIN`, `CAP_DAC_OVERRIDE` and `CAP_CHOWN` and is the service that
mounts removable media and handles device/accessory events. A live clean FAT32
test mounted read-write via CEConn's coding-derived `coding_ro:false` branch
despite `MOUNT_READONLY=YES`; removable-media mount policy is therefore not
uniformly read-only.

The connectivity domain also includes:

- `Connectivity`, `ConnStarter`, `WiCoME` and its `scp` subsystem;
- TCB and Bluetooth diagnostic/control services;
- `dmsserver` address-book/mobile-office instances;
- `dnsmasq` for the WLAN access point;
- `DevCtrlBrowser` and browser/DMS adapters.

The media domain includes `vmostMMP`, `vmostMSC`, virtual aux inputs, CD
servers and the media-detector adapters. These are predominantly vehicle/MOST
adapters rather than network services.

### Audio and tuner

Audio uses `jackd` with ALSA loopback devices, `AudioRoutingManager`,
`AudioProcess`, `jack_connect` helpers and vMOST audio paths. Tuner services
include `dev-tuner-dab`, `seamless`, `TunerApp`, and
`hifituner_srv`. Audio/tuner state is coordinated through the HMI and
platform lifecycle layers.

### Diagnostics and logging

- DLT components: `dlt-daemon`, `dlt-system`, `dlt-syslog` and per-service
  `--trc-dlt` adapters.
- Vehicle diagnostics: `vmostcdcfb`, `logistics-manager`, `demdbusserver`,
  `cdDiagServer`, `cdEjectServer`, `tcbDiagServer`, `videodiagnosis` and
  related D-Bus names.
- FIS: `fisd`, the file-integrity database and
  `com.magnetimarelli.LUPIN.FileIntegrityScanner`.

These components provide diagnostic paths that are separate from the
UDS/HSFZ programming path used for EVFS.

### Update, integrity and factory modes

`kisuswagnt` (agent) and `kisuswman` (manager) are root processes. Their normal
flow verifies signed SWUP packages before installation. A separately verified
SWIP-signature-stage extraction path in `kisuswagnt` can overwrite an existing
writable file as root from a crafted USB package before the placeholder SWIPs
fail XML/schema validation; the exploit chain and limits are documented in the USB research
repository. The KISU partition and AppFS are read-only; `/var` and the live
rootfs were writable in this debug state.

`fisd` checks a FIS hash database. The public analysis describes FIS as a
detector with diagnostic consequences, not a boot gate. Its exact enforcement
behaviour is still not fully established.

## 5. IPC and middleware

### D-Bus

The system bus is Unix-domain, not a TCP listener. Observed namespaces include:

```text
com.magnetimarelli.ENTRYNAV.KISU.*
com.magnetimarelli.EntryNav.*
com.magnetimarelli.EntryNav.Coding / SWT / CEConn
com.magnetimarelli.LUPIN.FileIntegrityScanner
com.magnetimarelli.*.diagnosis
com.windriver.PSM*
com.harman.diagnosis / CDRVEntryNavDiagnosis
org.genivi.layermanagementservice
org.genivi.sensorservice.gps
org.autosar.diagnostics.ddbser.demfw
```

`servicebroker` and the HARMAN `hbcom`/`hbshare` binaries bridge D-Bus, DSI,
vMOST and application services. KISU exports only narrow diagnostic/rollback
interfaces to the bus; its USB scanning is driven through the update/menu
state machine.

### vMOST and the MOST stack

`vmostd` runs as root and listens on TCP 1038. Many multimedia, audio, HMI,
navigation and diagnosis components connect to the vMOST transport. The
baseboard's SPC5668 gateway and HUD/MOST paths are outside the Linux rootfs;
the generic software stack reaches them through this middleware.

### HARMAN/PIA stack

The `hbcom` services (`harmanmost`, `AudioProcess`, `CarPia`, `servicebroker`,
DMS and persistency adapters) form the application middleware. They run under
the `hbcom`, `pia` and related accounts and communicate with the HMI and
platform services.

## 6. Network and security architecture

Live firewall inspection showed default `DROP` policies with explicit chains
for network interfaces, debug, connection services, navigation, speech and
syn-flood limiting. The root audit discovered a wider debug exposure than the
static pre-root work.

The field, field-hybrid and debug profiles are materially different:

- **field** blocks DLT 3490 and SSH 22; the 3804/3806 allowances exist but no
  process has been observed listening on either port;
- **field-hybrid** opens DLT 3490 on `eth0` and `usbDLink0`, plus 3804/3806,
  but still no SSH;
- **debug** adds SSH, DLT and the wider diagnostic ports.

In the observed debug state:

- SSH 22 and DLT 3490 are reachable on ENET in the debug state;
- root-owned NATP listens on 2011/6010 and is allowed by the debug/speech
  firewall chain (the field and hybrid profiles do not allow these ports);
- root-owned WiCoME `scp` listens on 2021 and is allowed by the debug
  connection chain (not in field or hybrid);
- `usbDLink0` debug rules open additional ports including vMOST 1038 and
  `hifituner_srv` 20000;
- many other processes bind on all interfaces but are dropped by the firewall.

The detailed port/service table and caveats are in the
[live root audit](live-root-audit-2027-01-01.md). No exploit request was sent
to the newly identified listeners.

The principal trust boundaries are:

1. **EVFS and boot firmware** — raw UDS flash with the stock SWE descriptor;
2. **KISU update parsing** — pre-verification archive handling versus signed
   package installation;
3. **USB/media parsing** — root `ceconn`, filesystem mounts and accessory
   plugins;
4. **Debug network modes** — root services exposed by the debug/hybrid
   firewall;
5. **D-Bus and local IPC** — many privileged services, but local/Unix-socket
   access in the observed state;
6. **Kernel and hardware** — old 3.1 kernel, no validated physical recovery
   path, and HFS+/filesystem parsing as a separate kernel surface.

## 7. How the EVFS path fits

The live EVFS method modifies the early `ev_fs` image's `debug_mode_manager`,
flashes it over UDS, and reaches a temporary debug root window. It then restores
the stock manager and leaves the two-byte `/var` switch set to `04 86`, so stock
code enters debug mode on later boots. The normal 130.026.001 path accepts this
even though it is not a signed SWUP update because it writes the firmware
through the raw UDS flash route and keeps the signed SWE descriptor.

The system is therefore not fundamentally “SSH disabled” or “no root”; it is a
vehicle appliance with a debug mode whose enablement is cryptographically and
physically controlled through diagnostic/write paths. The EVFS result shows
that the firmware-flash trust boundary is weaker than the package-signing
boundary.

## 8. Research map

| Question | Best next work |
|---|---|
| Can a stock unit be rooted from a USB stick? | USB-only root command access and a clean field-mode KISU install of the udev hook were demonstrated on the project car; a never-modified stock unit and cold-power persistence remain untested. See the [USB research record](../usb-research/README.md) |
| What new service-level candidates exist? | Static review of root NATP (2011/6010), WiCoME `scp` (2021), DLT 2.9.0 (3490) and the wider debug `usbDLink0` profile; no live fuzzing |
| Can the current car return to field mode? | Returned to field mode on 2027-01-02 by restoring the captured `08 24` switch; OBD SSH and DLT closed. The KISU-installed USB hook was subsequently removed and the original 96 rule restored. Next: controlled cold-power loss and final CheckMemory |
| Can a failed flash be recovered? | Use the completed private partition backups as evidence, then prove a restore procedure on a spare |
| Which kernel exposures remain? | HFS+ as the strongest known-CVE lead; needs UART/emulated kernel observability before hardware trials |
| What is the long-term HUD/AA path? | After root, use the public EntryNav2/CarPlay/AA research; not an initial entry vector |

## 9. Open questions and limits

- The software source is not available; this map is inferred from live process,
  unit, mount, socket and D-Bus state.
- The live audit was taken in debug mode with the EVFS run's residual state;
  field-mode service and firewall reachability still needs comparison after
  switch restoration.
- NATP and WiCoME protocols were not exercised. Their privilege, open ports
  and firewall allowance make them candidates, not findings.
- The 2027-01-01 private backup covers the critical software/system volumes;
  the approximately 26 GB navigation partition was not transferred and
  mtd2/mtd3 OOB metadata was unavailable through the mounted-UBI ioctl.
- FIS enforcement, LSM/grsecurity status and final recovery behaviour remain
  open.
