# Live root audit — 2027-01-01

This is the first security inventory taken with a root shell on the project car.
It records the **debug state**, not plain field mode: the EVFS/switch work left
SSH and the debug firewall active. Several services therefore run or are
reachable that should not be assumed reachable on an untouched unit.

The raw inventory was captured on 2027-01-01 from the `130.026.001` unit. The
public record is sanitized; private captures are outside Git.

## Interfaces

| Interface | Role observed | State |
|---|---|---|
| `lo` | loopback | up |
| `eth0` | ENET/HSFZ diagnostic Ethernet | up; link-local address in debug mode |
| `ecm0` | USB CDC ECM link toward the TCB | up; `160.48.0.0/16` |
| `dummy0` | dummy/debug interface | up; `1.2.3.4/8` |
| `uap0` | WLAN access point | administratively down; `172.16.222.1/24` assigned |

The firewall's default policies were `DROP` for INPUT, FORWARD and OUTPUT, with
explicit accept chains. Many application sockets were bound to `0.0.0.0` but
were dropped by the firewall; a bound socket is not automatically a remotely
reachable service.

## Confirmed debug-mode reachability

The root session itself proves SSH reachability on TCP 22 over the ENET path.
DLT on TCP 3490 was also reachable and returned the live stream. The current
`iptables-save` rules explain those openings:

- `debug-input-hsfz` accepts TCP 22, TCP 3490, UDP 47111, DHCP, UDP 6811,
  TCP 6801 and TCP 65200 on `eth0`;
- `debug-input-debug` accepts a wider set on `usbDLink0`;
- separate base chains accept selected connection, navigation and speech ports.

At the time of the audit there was **no** `usbDLink0` interface and no physical
USB-Ethernet test.

### Services that follow directly from firewall plus listener state

The listener table and current debug firewall make the following services
worth accounting for on `eth0`. Only SSH and DLT were actually exercised by the
owner session; the others are implied by the saved rules and bindings and still
need a direct connection test.

| Port | Listener | Running as | Firewall path | Evidence / status |
|---:|---|---|---|---|
| 22 | `sshd` | root | `debug-input-hsfz` | **Confirmed**: root login over ENET |
| 3490 | `dlt-daemon` | logging | `debug-input-hsfz` | **Confirmed**: DLT capture and query; version `2.9.0` |
| 2021 | `/opt/conn/WiCoME/subsystem/scp` | root | `conn-static-input` | Bound on all interfaces; not individually probed |
| 2011 | `/opt/speech/natp/bin/natp` | root | `speech-input` | Bound on all interfaces; not individually probed |
| 6010 | same `natp` process | root | `speech-input` | Bound on all interfaces; not individually probed |

Important non-findings:

- TCP/UDP **3804 and 3806** were accepted on `eth0`, but no process was
  listening on either port during the capture.
- TCP **3806**, **3804** and UDP **3804** are additionally in the debug USB
  chain, again with no matching listener.
- TCP **48925** is accepted by `speech-input`, but no listener was present. The
  `Speech` process was bound on **53302**, which the debug firewall did not
  accept.
- TCP **65200**, UDP **47111** and TCP **6801** were allowed but had no listener
  visible in the live socket table.
- The navigation firewall chains contained a fixed set of numeric ports that
  did not match the ports currently bound by the navigation processes. Treat
  those rules as stale/unproven for reachability.

This changes the earlier static picture: in the observed debug state the
root-owned NATP speech listener and the WiCoME `scp` listener are more
reachable candidates than the unmaterialised 3804/3806/48925 services. They
still require an interface and a protocol bug; binding alone is not a
vulnerability.

## Debug USB firewall is much broader

`debug-input-debug` on `usbDLink0` would additionally accept:

```text
TCP 22, 3333, 1038, 20000, 20002, 8888, 4004, 3490, 65200, 3806, 3804
UDP 47111, 3804
```

Several of those match active listeners:

- TCP 1038 — `vmostd`, root;
- TCP 20000 — `hifituner_srv`, `hifituner` user;
- TCP 4004 — `HmiMain3D`, root, but bound only on `127.0.0.1` during the
  audit, so the wildcard firewall rule does not make it externally reachable;
- over the base chains, the same NATP and WiCoME ports described above.

This is why enabling a physical debug USB-Ethernet adapter must be treated as
opening a larger application surface, not just as a replacement cable.
No physical adapter or USB mass-storage device was attached during the audit.

## Services bound but not allowed from `eth0`

Many IPC and application ports bind on `0.0.0.0` or loopback, including:

- service broker TCP 3744 and 3746;
- vMOST/vmostd TCP 1038;
- HMI TCP 4004 on loopback;
- HIFI tuner TCP 20000;
- the root Speech process TCP 53302;
- navigation, connectivity, DMS, persistency, audio and browser processes on
  dynamic high ports;
- dnsmasq on 53/67 for the down `uap0` hotspot;
- multiple system D-Bus services over a Unix socket, not TCP.

The default DROP rules blocked those from the ENET path during the audit.
The socket inventory is saved privately for later correlation with each
firewall profile.

## Privilege model

The system has a small set of fixed users and many service-specific accounts.
Key observations:

- `root` owns the boot/runtime middleware, HMI, connectivity, KISU, speech,
  NATP, vMOST, X, PSM, mounting and SSH processes.
- `nav` owns the navigation processes and AIBMap data.
- `hbcom` owns most HARMAN/MOST bridge and adapter processes.
- `logging` owns `dlt-daemon` and `dlt-system`; root owns `dlt.service`.
- `dbus` owns the system bus daemon.
- `ceconn`, `hmi`, `media`, `speech`, `udsdiag`, `hifituner`, `browser`, `pia`
  and `audio` are separate service identities.
- The `vmost` group bridges HMI, coding, UDS diagnostics, PIA, lifecycle and
  navigation; the `coding` group includes HMI, PIA and hbcom.

Setuid/setgid files found on the root filesystem included:

```text
/bin/su
/bin/debug_mode_manager-3.9.0
/bin/mount
/bin/umount
/bin/SetMMFactoryCoding
/bin/busybox
/bin/fusermount
/lib/dbus-1/dbus-daemon-launch-helper
/usr/bin/msr
/usr/bin/ssh-agent
/usr/bin/chfn
/usr/bin/chsh
/usr/bin/pkexec
/usr/bin/write
/usr/bin/cgexec
/usr/libexec/openssh/ssh-keysign
/usr/libexec/polkit-1/polkit-agent-helper-1
```

These are local privilege-boundary candidates, not initial network entry
points. `debug_mode_manager-3.9.0` is the setuid helper used by the debug
switch; its stock hash was verified live.

No SELinux or AppArmor command-line tools were present, but kernel LSM/grsec
enforcement was not conclusively tested. Grsecurity-socket group names exist
in the account database and should not be read as proof of enforcement either.

## D-Bus

The system bus exposed many Magnet Marelli, HARMAN, Wind River and GENIVI
services, including:

```text
com.magnetimarelli.ENTRYNAV.KISU.SWUPAGT
com.magnetimarelli.ENTRYNAV.KISU.SWUPMAN
com.magnetimarelli.EntryNav.CEConn
com.magnetimarelli.EntryNav.Coding
com.magnetimarelli.EntryNav.SWT
com.magnetimarelli.LUPIN.FileIntegrityScanner
com.magnetimarelli.entrynav.cd.diagnosis
com.magnetimarelli.entrynav.tcb.diagnosis
com.magnetimarelli.entrynav.video.diagnosis
com.windriver.PSM
com.windriver.PSMLink
com.windriver.PSMVideoserver
com.harman.diagnosis
org.genivi.layermanagementservice
org.genivi.sensorservice.gps
org.autosar.diagnostics.ddbser.demfw
```

Read-only KISU introspection showed PSM/diagnostic/rollback interfaces and no
obvious public USB-scan method. D-Bus is a local system-bus surface, not a
remote entry route by itself.

## Kernel and logging

- Linux `3.1.10-WR3.0.2ax_standard`, ARMv7.
- The live kernel command line reports `tegraid=20.1.4.0.0`, hardware `p852`,
  consistent with the Tegra 2/T20 family for this car.
- 859,632 kB RAM reported by `/proc/meminfo`; two ARMv7 cores.
- DLT daemon reports package `2.9.0 STABLE`, built Feb 7 2019. It is an old
  unauthenticated log service, but debug-provisioned reachability is not a
  pre-root vector. The exact TCP attack path still requires investigation.

## Updated route implications

1. **EVFS remains the working entry.** The root shell was obtained through it.
2. **KISU remains the best USB-only lead**, but is still unproven and now has
   its own repository and plan.
3. **NATP and WiCoME `scp` are newly visible root-service candidates.** In the
   debug state they are allowed by base firewall chains and bound to all
   interfaces. They need static and isolated protocol review; no payload was
   sent.
4. **3804/3806 and 48925 are not currently live services.** The allow rules
   alone are not evidence of reachable listeners.
5. **USB debug Ethernet is a larger exposure than the ENET debug state.**
   Physical adapter testing should record every allowed/active port and
   restrict the lab network.
6. **A full restore path is still needed.** Capturing the firewall and live
   service state at root is useful evidence, but does not make a boot failure
   recoverable.

No requests were sent to the NATP, WiCoME, vMOST, HMI, service-broker or
diagnostic sockets. They were only observed from root.
