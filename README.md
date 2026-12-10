# Custom Linux — Hyprland/Waybar State Snapshot

A portable, sanitized snapshot of the current desktop configuration on a Fedora Asahi Remix system. It captures the **configuration and reproducibility metadata**, not the base operating-system files.

Snapshot created: `2026-08-13T09:36:52+02:00`

## Current appearance settings

The default control UI uses compact monospace text, square borders, and flat
selection rows. Power, Bluetooth, Wi-Fi, the launcher, bar, and notifications
share this design while retaining the selected colour palette. See the
[control-panel style](UI_POLISH.md#default-control-panel-style-october-2026).

| Setting | Value |
|---|---:|
| Desktop compositor | Hyprland 0.56.0 |
| Bar | Waybar 0.15.0 |
| Waybar rendered height | **30 px** (about 80% of the original 38 px) |
| Waybar top/side margins | 5 px / 10 px |
| Text size | 12 px |
| Network icon/text size | 14 px |
| Tray icon size | 16 px |
| Hyprland inner gap | **4 px** |
| Hyprland outer gap | **4 px** |
| Display | 2560×1664 @ 60 Hz, scale 1.6 |
| Snapshot default theme | `obsidian-ember` |

The bar groups controls into two quiet surfaces and preserves the central notch clearance. Its top margin is 5 px, while the outer and inner window gaps are both 4 px. The [desktop polish guide](UI_POLISH.md) includes dark/light previews, interaction fixes, and installation instructions.

## Display settings

Open **Displays** from the app launcher or **OMA → Displays** to arrange monitors,
set resolution, refresh rate, text size and rotation, or mirror a screen.
Changes have a 20-second Keep/Revert confirmation with an independent recovery
worker. See [display controls and recovery](DISPLAY_SETTINGS.md).

## Repository contents

Four additional minimal themes are available: **Moss Stone**, **Slate Tide**,
**Clay Linen** (light), and **Plum Ash**. See the [theme previews and installation
guide](THEMES.md), or open the [interactive palette gallery](themes.html).

```text
dotfiles/
  .config/
    hypr/             Hyprland configuration
    waybar/           Waybar configuration and CSS
    kitty/            Terminal configuration
    btop/             System monitor theme/configuration
    rofi/              Menus and flyouts
    mako/              Notification styling
    obsidian-ember/    Theme palettes, templates, and wallpapers
    systemd/user/      Custom desktop-related user units
  .local/bin/          Custom `obsidian-*` desktop utilities
  .local/state/        Whitelisted theme selection only
manifests/
  rpm-installed.tsv             Exact installed RPM inventory
  dnf-userinstalled.txt         DNF user-installed package inventory
  flatpak-installed.tsv         Flatpak inventory
  font-families.txt             Available font families
  *-services-enabled.txt        Enabled unit names
  wallpapers.sha256             Wallpaper integrity checksums
  system-summary.txt            Sanitized system summary
screenshots/
  wifi-menu-*.png               Wi-Fi dropdown reference screenshots
scripts/
  restore-config.sh             Safe configuration restore helper
  iphone-usb-tether.sh          Connect iPhone internet over USB only
  verify-snapshot.sh            Integrity and secret-pattern checks
```

## Restore the configuration

Review the files first, then run:

```bash
git clone https://github.com/parham-yz/Custom_Linux.git
cd Custom_Linux
./scripts/restore-config.sh --apply
```

The restore script:

1. creates timestamped backups for overwritten files;
2. copies only the tracked configuration files into `$HOME`;
3. restores the selected wallpaper path portably;
4. reloads systemd user units and the running Hyprland/Waybar session when available.

It does **not** install packages or enable services automatically. Use the manifests to compare the target machine before installing anything:

```bash
comm -23   <(cut -f1 manifests/rpm-installed.tsv | sort -u)   <(rpm -qa --qf '%{NAME}\n' | sort -u)
```

Flatpak applications can be reviewed with:

```bash
cat manifests/flatpak-installed.tsv
```




## Personal assistant

The top-bar Hermes icon opens a small native panel for conversation, reminders,
and model settings. Click outside or press Escape to close it; the assistant stays
running. A status dot and independent health notifications show when it stops.
Press `Super+Ctrl+Shift+H`, or choose **OMA › Hermes assistant**. Email and calendar
connections can be configured later. See [HERMES_ASSISTANT.md](HERMES_ASSISTANT.md)
for installation, controls, privacy, and verification.

## Sleep and battery

Closing the lid suspends the laptop unless an external display is connected.
Hermes is an ordinary application and cannot keep the laptop awake: its former
keep-awake service is disabled and masked. There are two power modes: Efficient
(the default on battery: background services on the efficiency cores and a
capped CPU) and Full power (the default when plugged in). Either can be chosen
from the battery icon, Quick settings or Super+Ctrl+P until the charger is next
connected or removed. On battery the laptop suspends after 10 idle minutes. On
AC, charging stops at 80% unless **Charge to full** is on.
`obsidian-sleep-report` shows the drain of each suspend, lid closures that did
not suspend, and any lock blocking sleep now. See
[POWER_MANAGEMENT.md](POWER_MANAGEMENT.md) for the cause of the earlier
overnight drain and the Asahi suspend floor of about 0.9 W.

## Native AI coding agent

This desktop now includes an Omarchy 4-style native agent layer. It has a default
agent picker, lazy per-user installs, a dedicated launch shortcut, Waybar usage
status, a Rofi dashboard, OS-aware skills, and private click-to-diagnose crash
handoff. Press `Super+Shift+Ctrl+A`, choose **Coding agents** from the Hermes
icon's right-click menu, or run:

```bash
obsidian agent pick
```

Approval defaults to `ask`, and authenticated usage checks default to off;
Omarchy-style automatic approval and provider network checks are separate
opt-ins. See [AI_AGENT_INTEGRATION.md](AI_AGENT_INTEGRATION.md) for usage, privacy details,
provider limits, tests, and the official research sources.

## Automatic keyboard lighting

The keyboard light follows the ambient-light sensor: brighter in dark rooms,
gradually dimmer as the room brightens, and off in bright light. It starts at login
and operates independently of the screen-brightness hold.

After 60 seconds without input, the keyboard light switches off and returns when
you interact again. Keyboard-brightness keys still work; a manual adjustment lasts
two minutes before automatic control resumes. **Quick settings › Keyboard lighting**
toggles automation. Turning automation off leaves the current level under manual
control.

The user service is `obsidian-keyboard-light.service`; run
`obsidian-keyboard-light status` to inspect the brightness and sensor reading.

## Brightness hold

Click the small lightbulb beside the top-bar brightness indicator to hold the
current level for one hour. It changes to a highlighted lock with the minutes
remaining. Click again to resume automatic adjustment early; otherwise it resumes
when the hour ends, including after suspend. Manual brightness controls still
work, and their usual short pause does not shorten the one-hour hold.

The hold uses the existing ambient-light service and survives a service restart.
It ends on logout or reboot. If automatic brightness is disabled, enable it in
Quick settings first.

## Screenshots

Click the camera icon in the top bar for the themed Capture menu, or search for
**Screenshot** in the application launcher. **Super+Shift+S** selects a region;
**Super+Ctrl+Shift+S** captures the full screen. On the MacBook keyboard, Super is
the Command key. The original Print Screen shortcuts and **Super+Ctrl+C** capture
menu also remain available.

Screenshots are saved in `~/Pictures/Screenshots` and copied as PNG images to the
clipboard. The menu includes window capture, OCR, color picking, screen recording,
and a shortcut to the screenshots folder. Press Escape to cancel a region selection.

## Wi-Fi dropdown

Click the persistent Wi-Fi icon in Waybar to open the custom network menu. The
menu keeps the current network selected, sorts nearby networks by signal,
supports search, refresh, disconnect, radio on/off, saved credentials, and a
password prompt for new secured networks. Destructive actions are below the
network list, and free-form menu input cannot accidentally trigger an action.

| Wi-Fi enabled | Wi-Fi disabled |
|---|---|
| ![Wi-Fi network menu](screenshots/wifi-menu-enabled.png) | ![Wi-Fi disabled menu](screenshots/wifi-menu-disabled.png) |

## Bluetooth controls

The Bluetooth icon next to Wi-Fi reflects controller and connection state.
Left-click opens a matching Rofi device manager. It supports power control,
nearby-device scanning, pairing and trust authorization, connect/disconnect,
forgetting devices, battery display when BlueZ provides it, and direct audio
settings. Middle-click scans and refreshes the menu; right-click toggles power.
Headphones and headsets use the installed PipeWire/WirePlumber A2DP and HFP/HSP
profiles. PIN or passkey devices fall back to an interactive pairing terminal.

If the Apple Magic Keyboard (or another keyboard) shows as paired but will not
connect, typically after it was used with a Mac or iPad, run:

```bash
obsidian-bluetooth-repair            # default: any device named "Magic Keyboard"
obsidian-bluetooth-repair "K380"     # or part of another name, or a MAC address
```

It forgets the stale pairing, asks you to switch the keyboard off and on, then
pairs, trusts and connects it while it is discoverable. It accepts the pairing
confirmation, shows any passkey or PIN to type on the keyboard, retries refused
connections, and verifies the keyboard stays connected. No cable is needed; on
Linux the cable only makes it a wired keyboard.

## iPhone USB-only tethering

Connect and unlock the iPhone, enable **Settings → Personal Hotspot → Allow
Others to Join**, accept the Trust prompt when requested, then run:

```bash
./scripts/iphone-usb-tether.sh
```

On Fedora, the script installs `libimobiledevice-utils` if needed, pairs the
iPhone, connects its `ipheth` Ethernet interface through NetworkManager, tests
connectivity, and disables Wi-Fi so traffic uses only the USB cable. To leave
Wi-Fi enabled, pass `--keep-wifi`. To turn Wi-Fi back on later:

```bash
./scripts/iphone-usb-tether.sh --wifi-on
```

## Privacy and scope

The snapshot intentionally excludes:

- `/usr`, `/bin`, system libraries, kernels, firmware, and other base OS files;
- browser profiles, SSH/GPG keys, Git credentials, API keys, and environment files;
- network profiles and saved Wi-Fi passwords;
- clipboard history, logs, caches, PIDs, and personal documents;
- unrelated application/service configuration.

Only the whitelisted `current-theme` state is included from local state. Absolute home paths in the wallpaper selection are converted to a portable relative path.

## Compatibility

The configuration is tailored to Fedora Asahi Remix on Apple Silicon and a 2560×1664 internal display. Most dotfiles can be reused on other Hyprland systems, but package names, monitor scaling, power controls, brightness controls, and Apple-specific key bindings may require adjustment.

## Verify

```bash
./scripts/test-agent-integration.sh
/usr/bin/python3 scripts/test-hermes-assistant.py
./scripts/test-bluetooth-integration.sh
python3 scripts/test-bluetooth-repair.py
python3 scripts/test-desktop-ui.py
python3 scripts/test-capture.py
python3 scripts/test-brightness-hold.py
python3 scripts/test-keyboard-light.py
python3 scripts/test-minimal-themes.py
./scripts/verify-snapshot.sh
```

The tests exercise coding agents, the personal assistant, Bluetooth, desktop interactions, and theme rendering in isolation. The final command checks file hashes and scans snapshot text for common secret patterns. The authoritative integrity list is `SHA256SUMS`.
