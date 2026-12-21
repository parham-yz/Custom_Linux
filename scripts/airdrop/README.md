# Receive iPhone AirDrop files on the M2 MacBook Air

This is a five-minute, on-demand receiver for the 13-inch 2022 M2 Air running
Fedora Asahi Remix 44, Broadcom BCM4387 (`14e4:4433`) and the custom 16 KiB
`7.1.13-fairydust-usbc+` kernel. It uses the iPhone's built-in AirDrop sheet
and [Omdrop](https://github.com/netmojo-systems/omdrop-plugin) on Linux.
Only iPhone-to-Linux reception in Everyone mode was tested.

## Waybar

After `./build`, run `./install-waybar` as your desktop user. The installer
backs up the current bar under `~/.local/state/obsidian-airdrop/`, copies the
receiver into `~/.local/share/obsidian-airdrop/`, and adds the button beside
Bluetooth. Reload Waybar with `pkill -USR2 -u "$(id -u)" -x waybar`.
Run `python3 test-waybar.py` for the offline UI tests.

- Left-click the grey rings to start a five-minute session. Approve the local
  admin prompt. Keep dock Ethernet connected and save work first.
- Pulsing rings indicate startup or Wi-Fi restoration. To cancel startup,
  click again and dismiss any pending authentication prompt.
- Green rings and a countdown indicate a running receiver. Left-click to stop
  early. Wait until an upload finishes before stopping.
- Right-click to open `~/Downloads/AirDrop/` in Dolphin even when the receiver is off.
- Check the sender on the desktop notification and choose Accept or Decline in Rofi.

The button launches a transient user service. It never starts the radio at login.
The installed app and the terminal command below share a session lock. Check
`journalctl --user -u obsidian-airdrop.service -n 40` for startup problems.
If the firmware fails its transmit checks, let Wi-Fi reconnect before retrying.

## Terminal use

Save open work. Keep dock Ethernet (`enu1u1u2`) connected with a default route.
Wi-Fi (`wld0`) must already be connected. The test briefly disconnects Wi-Fi
at startup and shutdown. An experimental kernel module can hang the machine.
Keep the laptop awake and on the same Wi-Fi network until rollback completes.

From this directory, as your desktop user, run these commands on a fresh checkout.

```bash
./build
./receive --check
./receive
```

On this machine the local build is cached. Use `./receive` for subsequent windows.
Review the scripts and build inputs before approving the local admin prompt.
The checksum file in `.local/` checks for accidental changes. Treat the build
directory and checkout as trusted code because the radio helper runs as root.

1. Wait for the terminal to show the deadline. The firmware may take two minutes
   to start transmitting. Keep the terminal open.
2. On the iPhone, turn on Bluetooth and Wi-Fi, choose **Everyone for 10 Minutes**,
   and open Photos → Share → AirDrop. Look for **Asahi MacBook Air** under Other Devices.
   Reopen the share sheet if needed.
3. Start with one photo. Check the sender on the Mac and select **Accept** in Rofi
   within 45 seconds. Each request requires a new decision. An unanswered request
   appears as declined on the iPhone.
4. Check `~/Downloads/AirDrop/`. A batch can follow the first photo. This trial
   caps each transfer at 2% of the free space on the destination filesystem.
   Leave time for the whole upload before the five-minute deadline.

The receiver uses a temporary self-signed identity. Everyone nearby may request
a transfer. The Bluetooth advertisement carries zero contact hashes. The receiver
checks that the connection arrived on `awdl0` and leaves links unopened.
No Apple login, permanent firewall rule, startup service or installed module is needed.

## Build and radio details

Use the Fedora toolchain in `/usr/bin`. The build needs Git, curl, tar with zstd,
patch, make, GCC, binutils, flex, bison, Perl, OpenSSL and ELF development headers,
Rust with its standard library sources, Clang/libclang and bindgen.
Runtime tools include NetworkManager, iw, iproute, kmod, util-linux, Python 3
with dbus and PyGObject, BlueZ, polkit with a desktop agent, Mako, notify-send,
jq and Rofi. The build uses a temporary sparse kernel checkout under `/tmp`.

- [Asahi kernel revision](https://github.com/AsahiLinux/linux/tree/ce9f2eba72c061a50b2d790450e90af3439d8c24)
  and the exact installed boot configuration. This kernel has no installed build
  tree and disables CONFIG_MODVERSIONS. The recipe prepares the headers and
  supplies names from live exported symbols to modpost. It checks vermagic and
  compares WCC machine code. These checks cannot prove full binary compatibility.
- [Omdrop AWDL revision](https://github.com/netmojo-systems/omdrop-awdl/tree/cbdd3d8a4654f9312b895e91a65d096656a34888)
  with patches 0001–0009 and 0015–0019 on its vendored driver. Diagnostic
  patches 0010–0014 are omitted. Only the main brcmfmac module is swapped in memory.
- [ARM64 receiver 1.0.1](https://github.com/netmojo-systems/omdrop-plugin/releases/tag/v1.0.1)
  extracted from the package after checking its pinned SHA-256 digest.
- `fedora.patch` adapts the upstream helpers to NetworkManager's stable per-network
  MAC addresses, reads new kernel messages without clearing the log, and keeps
  NetworkManager changes in `/run`. It adds a 16-slot schedule with channels
  44, 149, 6 and the connected Wi-Fi channel (48 in the successful trial).
  Firmware and advertised slots use the same table.

## Test record and recovery

On 2026-12-21 the initial 48/149 schedule answered a discovery query but the
iPhone did not show the laptop. The revised schedule reached AirDrop discovery
before Bluetooth wake started. We observed one upload of one HEIC and another
of 13 HEIC files. All 14 filenames and sizes matched the original offer
(30,026,174 bytes total). Both uploads received HTTP 200. This test does not
isolate the effect of each radio setting. The scripts consolidate the steps
from that session.

The normal exit path stops discovery, disables AWDL, removes the interface,
reloads the original module, compares its build ID and reconnects the original
Wi-Fi profile. The kernel records out-of-tree and unsigned module flags until
reboot. The installed modules, boot files and default kernel stay unchanged.

If a crash or interruption prevents cleanup, save work and reboot into the
existing default kernel. This reloads the installed driver and clears the
temporary settings under `/run`. Verify with the following commands.

```bash
nmcli -t -f DEVICE,STATE device
test ! -e /sys/class/net/awdl0
test ! -e /sys/module/brcmfmac/parameters/awdl_trace
ss -lnt 'sport = :8771'
```

The generated artifacts stay in the ignored `.local/` directory. Photos,
receiver keys and session logs do not belong in this repository.
