# Connectivity and Bluetooth access — offline assessment

**Date:** 2027-01-02

**Status:** Offline analysis of the 2027-01-01 system dump, root filesystem and
extracted application filesystem. No car, phone, network or USB action was
performed for this record, and no helper was implemented.

This note records the questions left after the KISU/USB work: could the
headunit get internet through its built-in telematics hardware; what the
negative Wi-Fi AP test says about the radio and antenna; and whether a
KISU-injected helper could expose SSH over Bluetooth. It complements the
[live root audit](live-root-audit-2027-01-01.md), the
[system architecture](system-architecture.md) and the
[research log](research-log.md).

## Bottom line

- Root on the headunit does not create an internet uplink. The separate TCB is
  a real cellular data device, but it is provisioned for BMW services, had no
  active bearer in the captured state, and cannot be converted into a
  general-purpose consumer hotspot by local routing or firewall changes.
- The Wi-Fi radio is present (Marvell SD8688-B1). The failed AP tests point to
  an unavailable or ineffective RF/antenna path rather than a missing Wi-Fi
  module, but that has not been confirmed by physical inspection.
- Bluetooth is not the CarPlay or Android Auto session transport. Those use USB
  for wired sessions and Wi-Fi for wireless sessions; Bluetooth handles
  discovery, setup and some call/control functions.
- SSH over Bluetooth is a plausible local management path **only if** the
  proprietary Bluetooth stack can first bring up a Bluetooth PAN network
  interface with an IP address. KISU provides the root-write/command path for a
  helper, but it cannot create that bearer. The image has the kernel and stack
  support, but no BlueZ userland; this has not been tested on the car.

## 1. TCB internet: real hardware, service-specific bearer

The live capture shows the TCB's USB CDC ECM interface:

```text
ecm0   160.48.199.225/16   up
```

The connectivity configuration names it `PKTCB` and uses a serial command
channel at `/dev/ttyTCM0`; the `Connectivity` binary also contains a TCB
liveness check to `160.48.199.226`. This confirms a real telematics modem and
a headunit stack built to use it.

It does not confirm an internet session. In the captured state:

- the main routing table had only `default dev dummy0`, a sink;
- `ecm0` had only its `/16` connected route;
- the TCB firewall/NAT chains were empty.

The network stack uses per-application marks and per-bearer routing tables
(`devTCB`, `devBT`, `devComp`). When a data call opens, it marks selected
headunit traffic and masquerades it for that bearer. This is application-level
data connectivity for headunit services, not a LAN-to-WAN gateway.

The provisioning data in `/var` is BMW-specific: the populated access data is
the BMW backend-to-vehicle service APN, not a consumer internet APN. The TCB
has its own SIM, modem firmware and authorisation. Root on the Tegra cannot
make that SIM data-capable, change carrier entitlement, or give the TCB a NAT
service it does not implement. There is no extra headunit exploit to run here;
local root is already the maximum useful privilege on this side of the link.

The 2015 TCB generation is from the 3G/2G era, as reflected in BMW's
[3G sunset guidance](https://www.bmw.co.uk/uk/s/article/Where-can-I-find-information-about-the-3G-Sunset-X8DL9?language=en_GB);
later [TCB2/LTE hotspot hardware](https://www.bimmerfest.com/attachments/08-2_g12-telephone-pdf.545049/)
was documented with a separate consumer data connection. In either case,
hotspot access is not an automatic consequence of the telematics SIM. The
remaining useful local test is whether an active TCB bearer permits public
egress. When the car is available, open the normal online service and use one
temporary host route:

```sh
ip route show table devTCB
ip route add 1.1.1.1/32 via 160.48.199.226 dev ecm0
ping -I ecm0 -c 3 1.1.1.1
ip route del 1.1.1.1/32
```

Remove the route even if the ping fails. Do not probe `/dev/ttyTCM0` with
arbitrary AT commands; the TCB is involved in eCall and BMW Assist. If public
egress fails, the TCB is not a practical internet route.

## 2. Wi-Fi: present radio, likely missing or ineffective antenna path

The headunit has a Marvell SD8688-B1 / RF868X / FP44 SDIO module. The vendor
`uaputl` utility reports the radio on and the BSS started, and the driver's
transmit counter advances while the AP is running. On this car, however, the
SSID was not visible to a client even after the explicit-AP-MAC and WPA2
workarounds and retries on channels 1, 6 and 11. The interface stayed without
carrier, and no station joined, so DHCP and SSH over the AP were never reached.

The radio's "antenna A/B" setting is only a software RF-path selection; it
does not prove that an antenna is connected. A same-module reference reports
that with the car's Wi-Fi antenna a phone at the dashboard measured around
-43 dBm, while without the antenna one car measured -80 to -87 dBm and another
AP was not visible at all. The local failure is consistent with that
missing-antenna case. See the [same-module reference](https://github.com/valinet/nbt-aacp/blob/main/docs/WIRELESS-LOCAL-WIFI.md).

The retained EntryNav RFQ text records "Wi-Fi deleted" in its later revision
history and its rear-connector list has no WLAN antenna connector; Bluetooth
has a separate FAKRA connector. That is design-level context, not a physical
inspection of this unit.

The conclusion is therefore "no usable Wi-Fi RF path", not "no Wi-Fi module".
It could be an unfitted antenna, a disconnected or damaged coax/connector, a
failed RF front end, or a remaining AP-mode issue. Physical inspection or a
bench antenna test is needed to distinguish them. This does not affect the
internet assessment: Wi-Fi could only provide a local access point, not an
upstream, and station mode was not tested.

## 3. Bluetooth is not a projection link

CarPlay and Android Auto do not use Bluetooth for the screen/video stream;
Bluetooth bandwidth is not sufficient and neither protocol is designed that
way. Wired CarPlay/Android Auto use USB. Wireless CarPlay and Android Auto use
Bluetooth for discovery/setup and a direct Wi-Fi link for the session. Some
call-audio or control functions can still use Bluetooth independently.

Projection also uses the phone's own data connection rather than requiring
the headunit to be online. Giving the headunit an internet tether therefore
does not enable CarPlay or Android Auto.

The project status is unchanged: the best live CarPlay session is a wired
chain on an F31 test car, not the owner's 2015 318d; Android Auto has only a
real-phone/emulated-HMI result so far. See the [CarPlay index](carplay/README.md)
and [Android Auto index](android-auto/README.md).

## 4. SSH over Bluetooth requires a PAN bearer first

KISU now provides a proven root file-write primitive and a udev-based root
command channel. That gives a delivery path for commands or a helper, but it
does not itself make Bluetooth an IP network.

The image contains useful PAN building blocks:

- the `bnep` and `rfcomm` kernel modules;
- a `synflood-pan` firewall chain;
- `PANU` in the Bluetooth profile list;
- a `NetworkingService_2` / `pan0` configuration overlay and a `BtCtrl_PAN0`
  entry in the connectivity options.

The blocker is the userland. There is no BlueZ (`bluetoothd`, `pand`,
`hciconfig` or `hcitool`) in the image. The proprietary HARMAN/BSS stack owns
the Bluetooth controller and exposes these profiles on its own terms, so a
script cannot simply call `pand`. A helper also cannot rely on the kernel
`bnep` module alone; a BNEP connection still has to be negotiated with the
phone.

If the existing BSS/Connectivity PANU path can be activated through the normal
HMI or coding, the interface would be the bridge:

```text
phone (PAN network host, NAP)
    <-- Bluetooth PAN / BNEP -->
headunit (PANU, pan0 or bnep0, IPv4)
    <- sshd, restricted to that interface
phone SSH client
```

The link can be local; internet is not required for the phone to reach a PAN
client. The remaining work would be:

1. Pair the phone and enable its Bluetooth tethering.
2. Check whether `pan0`/`bnep0` appears and receives an IPv4 address. If not,
   inspect the car's PAN/DUN/Online Services coding and the normal HMI
   trigger.
3. Once the interface exists, use root to add a temporary TCP 22 input rule
   for that interface, start `/usr/bin/sshd` bound to its address, and test
   with a key-based login from the phone.
4. Only after that works, package the watcher/SSH helper through KISU. A udev
   network rule or small service could wait for the PAN interface, start
   `sshd`, and tear the rule down when the interface disappears.

Replacing the existing Bluetooth stack with BlueZ is not a small change and
would risk hands-free/audio profiles; it is not recommended as the first
approach. DUN/PPP is also a poor primary route because modern phones generally
no longer expose a Bluetooth DUN modem. A custom RFCOMM tunnel would work only
with a companion application and is a larger project.

This path has not been tested and no helper has been written. A persistent SSH
service in field mode would be a security regression unless it is restricted
to the PAN interface, uses key-only authentication, and is gated by an explicit
indicator such as a pairing/marker state. Test it first with the normal debug
root available as a fallback, not as a permanent KISU installation.

## 5. Open gates

- **TCB:** does the normal online service bring up a call, and does a single
  public address pass through it?
- **Wi-Fi:** physical RF/antenna inspection, if the hardware itself is worth
  pursuing. A repair would still not supply an internet upstream.
- **Bluetooth:** can the existing stack create a PAN interface for a paired
  phone? This is the gate for SSH over Bluetooth; KISU packaging comes later.
- **Projection:** wired USB remains the focus for CarPlay and Android Auto.
  Bluetooth tethering is unrelated to their media path.

No new code, network configuration, payload, car-side service or phone pairing
was added. Raw captures and the detailed private analysis remain in the
private workspace.
