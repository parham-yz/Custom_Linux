# Sleep and battery drain — 2026-12-08

## Cause

The laptop often did not suspend when the lid closed. The cause was
`hermes-keep-awake.service`, a user service added on 22 October. While Hermes
was working, it held a login1 lock on `idle:sleep:handle-lid-switch` in block
mode. logind never overrides a `handle-lid-switch` lock, so with the lock held
a closed lid did nothing.

The service decided whether Hermes was working from the `active_agents` field
in `~/.hermes/gateway_state.json`. The gateway writes that field when a chat
turn starts or ends, but not when a cron job ends. The morning briefing runs as
a cron job soon after boot or wake. After it ran, the file reported one active
task indefinitely, while the gateway itself reported none. On 8 December the
file said `active_agents: 1` and the gateway's live `active-work` answer said
`0`.

The lock also included `idle`. swayidle turns off all its timeouts while any
idle lock exists, so the screen did not turn off and the idle suspend never
ran.

Evidence from the journal and UPower's battery history:

| Lock taken | Released | What happened |
|---|---|---|
| Nov 21 12:36 | Nov 22 04:30 (boot ended) | Lid closed 2.0 h without suspending |
| Nov 22 09:28 | Nov 23 18:22 | — |
| Nov 24 13:38 | Nov 25 15:29 | Lid closed 2.4 h and 2.0 h without suspending |
| Nov 28 15:10 | boot ended without shutdown | — |
| Dec 01 09:08 | Dec 01 21:39 | Lid closed 1.3 h, 1.3 h and 4.3 h awake, drawing 3.7–8.7 W; battery 100% → 7% |
| Dec 02 09:36 | battery empty 21:53 | 3.65 W for 12 h; 100% → 2% |
| Dec 07 08:41 | battery empty 13:58 | 10.6 W for 3.4 h; 100% → 2% |
| Dec 08 08:10 | removed 08:42 | — |

Before 21 November the lock was held for a few minutes at a time, as intended.

Published measurements put a suspended M2 Air on current Asahi kernels at about
0.9 W; this machine has not been measured suspended yet. With the lock stuck,
it used 3.7–10 W, which empties the 43.8 Wh battery in 4–12 hours.

## Fix

Hermes is now an ordinary application with no say over sleep.

- `hermes-keep-awake.service` is stopped, disabled and masked (its unit path is
  a link to `/dev/null`), so it cannot be started again by accident.
- Its script and unit were moved to
  `~/.local/state/obsidian-ember/backups/power-20261208-083434/`.
- The Hermes gateway itself takes no sleep lock and runs at normal priority.

Closing the lid now suspends the laptop unless an external display is
connected. This matches macOS, where no app can stop the Mac sleeping when the
lid closes on battery. A Hermes task that is running at that
moment is frozen with the rest of the session. Its network connections drop,
so it may fail or retry after wake. Missed cron jobs run after wake.

To undo, run `systemctl --user unmask hermes-keep-awake.service`, then copy the
two files back from the backup folder and enable the service.

## Battery and AC policy

The policy assumes that AC power means a desk and heavier work, and that battery
means travel with mail, maps and browsing. It copies macOS: background work runs
on the efficiency cores, foreground apps may still use the performance cores,
and heavy background jobs wait for the charger. macOS never switches the
performance cores off, and Asahi cannot take cores offline anyway. An idle
performance cluster powers down by itself.

There are two power modes:

- **Efficient** is the default on battery.
- **Full power** is the default when plugged in.

You can choose either at any time from:

- the power panel (click the battery icon);
- **Quick settings › Power mode**;
- `Super+Ctrl+P`.

A manual choice lasts until the charger is next connected or removed. At that
point the default for the new power source applies again. **Automatic** in the
power panel returns to the default straight away.

| | Efficient | Full power |
|---|---|---|
| tuned profile | `obsidian-low` (schedutil) | `obsidian-high` (performance governor) |
| CPU limit | efficiency cores 1.75 GHz, performance cores 1.97 GHz | none (2.42 / 3.20 GHz) |
| Background services | efficiency cores only | all cores |
| Brightness, blur, animations | brightness capped at 55%; blur and animations off | brightness unchanged; blur and animations on |
| Idle screen | dims to 3% at 2 min, turns off at 3 min | turns off at 2 min on battery, 5 min on AC |

Some settings depend on the power source, not the mode:

| | Battery | AC |
|---|---|---|
| AI usage refresh (every 15 min) | paused | running |
| Hermes | running | running |
| Suspend when idle | 10 min | 3 h |
| Charging | — | stops at 80% |

In Efficient mode any input restores the previous brightness at once.
Automatic brightness is paused while the screen is dimmed. Media playback and
the Keep awake toggle prevent both the dimming and turning the screen off.

Full power uses the performance governor, so busy cores run at full clock
speed at once. That is the quickest setting, but the fanless chassis gets
warmer. On battery it drains noticeably faster than Efficient.

Background services are `hermes-gateway`, the `obsidian-*` services, and the
file, keyring, accessibility and permission helpers. Speech-to-text, audio and
the portals that draw dialogs stay on every core because you wait on them. A
background service started after switching to Efficient is not pinned until the
mode is next applied.

**Charge to full** (Quick settings) charges to 100% until the next unplug,
then the limit returns to 80%.

`obsidian-power` applies all of this when the charger is connected or removed.
`obsidian-power status` shows the mode, CPU limits and charge limit, and
`obsidian-power mode` prints `efficient` or `full`. The older command names
`low`, `battery`, `balanced`, `ac` and `high` map to the two modes.

### Why the earlier battery mode did nothing

On 8 November at 10:43, `/etc/tuned/active_profile` was emptied; the cause is
unknown. Since then tuned has loaded profiles without applying them. On battery,
the "CPU limited" notice was shown, but the limits, governor and sysctl
settings never changed. tuned's log shows the last applied profile at 10:18
that day.

### System half (needs root once)

`scripts/power-policy/install-system-power` (run it with `pkexec` or `sudo`)
installs the tuned profiles and re-activates tuned. It also installs the 80%
charge limit as a udev rule that lets the `wheel` group change it, and the
`Delegate=cpuset` drop-in for `user@.service`. It copies the files it replaces
to `/var/lib/obsidian-power/backup-<time>/`. Pinning takes effect from the next
login.

To undo:

1. Delete `/etc/udev/rules.d/90-obsidian-charge-limit.rules` and
   `/etc/systemd/system/user@.service.d/90-obsidian-cpuset.conf`.
2. Restore the tuned profiles from the backup folder.
3. Reboot.

Test: `python3 scripts/test-power-policy.py` runs `obsidian-power` against
stand-in system commands.

## Checking drain

```bash
obsidian-sleep-report            # last 14 days
obsidian-sleep-report --days 30
```

The report reads the journal and UPower's history. It changes nothing. It shows:

- each suspend on battery, with its %/h and watts;
- lid closures where the laptop stayed awake, with the average watts;
- any lock that is blocking sleep now.

A suspend that drained much more than the usual 0.9 W is marked.

Test: `python3 scripts/test-sleep-report.py`.

## What to expect

On current Asahi kernels the suspended floor for an M2 Air is about 0.9 W, or
roughly 2% per hour. A full battery lasts about two days suspended. On macOS
the same machine loses only a few percent per day. That gap is in the kernel,
not in settings:

- Linux on these Macs has only `s2idle`.
- The display coprocessor, many SoC power domains and the Wi-Fi PCIe link stay
  powered during suspend.
- macOS puts the fabric and memory controller into a low-power state.
  Asahi's driver for this (`pmgr-misc`) covers only M1/M2 Pro, Max and Ultra
  chips, not the M2 (t8112).

An Asahi developer wrote in February 2025 that no user setting closes the gap.

Sources:

- [Fedora discussion on Asahi sleep, including marcan's comment](https://discussion.fedoraproject.org/t/suspend-mode-and-energy-saving/143982)
- [M2 Air measurements under Asahi and macOS](https://github.com/AsahiLinux/asahi-installer/issues/252)
- [pmgr-misc patch](https://lkml.iu.edu/2607.0/08484.html)
- [Asahi 7.0 progress report](https://asahilinux.org/2026/04/progress-report-7-0)
- [Apple IOPMLib.h, on lid-close sleep and assertion timeouts](https://raw.githubusercontent.com/apple-oss-distributions/IOKitUser/main/pwr_mgt.subproj/IOPMLib.h)

## Considered and not changed

- **Bluetooth in sleep.** The existing `obsidian-bluetooth-sleep.service`
  already unloads `hci_bcm4377` before sleep.
- **USB controller wakeup.** It is already disabled.
- **Wi-Fi rfkill during sleep.** Reported savings are about 20–40 mW, measured
  on other models. That is not worth the risk of Wi-Fi not returning.
  NetworkManager already takes the link down.
- **Hibernation and timed wake.** Asahi disables hibernation (`/sys/power/disk`
  reads `[disabled]` here). `rtc_macsmc` has no alarm, so a timed wake to check
  the battery and power off is not possible on stock kernels.
- **Kernel and device tree.** This `fairydust` build keeps the `atc1_common`
  USB-C power domain always on so that DisplayPort alt mode works; its cost is
  not known. The power-management coprocessor (PMP) driver is opt-in through
  `APPLE_USE_PMP` in the device tree. It saves about 0.5 W at idle on an M1
  Pro; its effect on the M2 is not known. Both would need a rebuilt device
  tree, and neither was changed.
- **Status bar polling.** The bar runs `obsidian-status bar`, a Python script,
  every 2 seconds. That costs about 50 ms of CPU each time, or about 2.5% of one
  core. A longer interval, plus a signal when a toggle changes, would remove most
  of that cost.
- **Upstream Hermes.** The stale `active_agents` field in
  `gateway_state.json` should be reported to the Hermes project.
