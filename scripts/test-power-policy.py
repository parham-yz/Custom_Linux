#!/usr/bin/env python3
"""Verify obsidian-power's battery policy with stand-in system commands.

Covers: the two modes (Efficient pins background services to the efficiency cores, Full power
releases them), their defaults by power source, the old mode names, the usage-refresh timer
paused on battery, the 80% charge limit and its "Charge to full" toggle, and the toggle ending
at the next unplug.
"""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
POWER = ROOT / 'dotfiles/.local/bin/obsidian-power'

UNITS = ['hermes-gateway.service', 'obsidian-idle.service', 'gvfs-daemon.service', 'pipewire.service',
         'hyprwhspr.service', 'xdg-desktop-portal-gtk.service', 'xdg-permission-store.service']
SHIMS = {
    'systemctl': '''#!/bin/bash
printf '%s\\n' "$*" >> "$TEST_LOG"
if [[ "$*" == *list-units* ]]; then
  for unit in $TEST_UNITS; do printf '%s loaded active running stand-in\\n' "$unit"; done
fi
''',
    'busctl': '''#!/bin/bash
printf 'busctl %s\\n' "$*" >> "$TEST_LOG"
if [[ "$*" == *get-property* ]]; then printf 's "%s"\\n' "$(cat "$TEST_PROFILE" 2>/dev/null || echo balanced)"; fi
if [[ "$*" == *set-property* ]]; then printf '%s\\n' "${@: -1}" > "$TEST_PROFILE"; fi
''',
    'notify-send': '#!/bin/bash\nprintf "notify %s\\n" "$*" >> "$TEST_LOG"\n',
    'brightnessctl': '#!/bin/bash\nprintf "apple-panel-bl,backlight,51,10%%,509\\n"\n',
    'rfkill': '#!/bin/bash\nexit 0\n',
    'upower': '#!/bin/bash\nwhile true; do echo "device changed"; sleep 0.1; done\n',
}


def setup(base):
    shims = base / 'bin'
    shims.mkdir()
    for name, body in SHIMS.items():
        (shims / name).write_text(body)
        (shims / name).chmod(0o755)
    cpus = base / 'cpu'
    for n in range(8):
        (cpus / f'cpu{n}').mkdir(parents=True)
        (cpus / f'cpu{n}/cpu_capacity').write_text('571\n' if n < 4 else '1024\n')
    (base / 'ac').write_text('0\n')
    (base / 'limit').write_text('100\n')
    return {**os.environ, 'PATH': f'{shims}:/usr/bin:/bin', 'HOME': str(base), 'XDG_STATE_HOME': str(base / 'state'),
            'OBSIDIAN_AC_ONLINE_PATH': str(base / 'ac'), 'OBSIDIAN_CHARGE_LIMIT_PATH': str(base / 'limit'),
            'OBSIDIAN_CPU_ROOT': str(cpus), 'TEST_LOG': str(base / 'log'), 'TEST_PROFILE': str(base / 'profile'),
            'TEST_UNITS': ' '.join(UNITS)}


def run(env, *args):
    Path(env['TEST_LOG']).write_text('')
    subprocess.run(['bash', str(POWER), *args], env=env, check=True, capture_output=True, text=True, timeout=20)
    return Path(env['TEST_LOG']).read_text()


def pinned(log, cpus):
    return {line.split()[3] for line in log.splitlines()
            if line.startswith('--user set-property --runtime') and line.endswith(f'AllowedCPUs={cpus}')}


def test_modes(env, base):
    log = run(env, 'efficient')
    assert pinned(log, '0,1,2,3') == {'hermes-gateway.service', 'obsidian-idle.service', 'gvfs-daemon.service',
                                      'xdg-permission-store.service'}, log
    assert '--user stop obsidian-agent-usage.timer' in log
    assert 'ActiveProfile s power-saver' in log
    assert 'background work on efficiency cores' in log
    assert (base / 'limit').read_text().strip() == '80', 'the 80% limit is applied'

    log = run(env, 'full')
    assert pinned(log, '') == pinned(run(env, 'efficient'), '0,1,2,3'), 'Full power releases the same services'
    log = run(env, 'full')
    assert 'ActiveProfile s performance' in log
    assert '--user stop obsidian-agent-usage.timer' in log, 'usage refresh follows the power source, not the mode'
    (base / 'ac').write_text('1\n')
    log = run(env, 'efficient')
    assert '--user start obsidian-agent-usage.timer' in log
    (base / 'ac').write_text('0\n')
    for old, new in (('battery', 'power-saver'), ('ac', 'performance'), ('low', 'power-saver'),
                     ('balanced', 'performance'), ('saver', 'power-saver'), ('high', 'performance')):
        run(env, old)
        assert (base / 'profile').read_text().strip() == new, f'old name {old!r} still works'


def test_auto_and_toggle(env, base):
    profile = lambda: (base / 'profile').read_text().strip()
    mode = lambda: subprocess.run(['bash', str(POWER), 'mode'], env=env, capture_output=True, text=True).stdout.strip()
    run(env, 'efficient')
    (base / 'ac').write_text('1\n')
    run(env, 'auto')
    assert profile() == 'performance' and mode() == 'full', 'Full power is the default on AC'
    (base / 'ac').write_text('0\n')
    run(env, 'auto')
    assert profile() == 'power-saver' and mode() == 'efficient', 'Efficient is the default on battery'
    run(env, 'toggle')
    assert mode() == 'full', 'Full power can be chosen on battery'
    run(env, 'toggle')
    assert mode() == 'efficient'


def test_charge_toggle(env, base):
    assert run(env, 'charge-full', 'status') == ''
    out = subprocess.run(['bash', str(POWER), 'charge-full', 'status'], env=env, capture_output=True, text=True).stdout
    assert out.strip() == 'off'
    log = run(env, 'charge-full', 'toggle')
    assert (base / 'limit').read_text().strip() == '100' and 'until you next unplug' in log
    log = run(env, 'charge-full', 'toggle')
    assert (base / 'limit').read_text().strip() == '80' and 'stops at 80%' in log
    (base / 'limit').chmod(0o444)
    out = subprocess.run(['bash', str(POWER), 'charge-full', 'status'], env=env, capture_output=True, text=True).stdout
    assert out.strip() == 'unavailable'
    (base / 'limit').chmod(0o644)


def test_unplug_ends_charge_full(env, base):
    (base / 'ac').write_text('1\n')
    run(env, 'charge-full', 'on')
    daemon = subprocess.Popen(['bash', str(POWER), 'daemon'], env=env, start_new_session=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.0)
        assert (base / 'limit').read_text().strip() == '100', 'on AC the toggle holds'
        (base / 'ac').write_text('0\n')
        deadline = time.time() + 10
        while time.time() < deadline and (base / 'limit').read_text().strip() != '80':
            time.sleep(0.1)
        assert (base / 'limit').read_text().strip() == '80', 'unplugging ends "Charge to full"'
        assert not (base / 'state/obsidian-ember/power/charge-full').exists()
        time.sleep(0.5)
        assert (base / 'state/obsidian-ember/power/mode').read_text().strip() == 'efficient'
        assert (base / 'profile').read_text().strip() == 'power-saver', 'unplugging switches to Efficient'
    finally:
        os.killpg(daemon.pid, signal.SIGTERM)
        daemon.wait(timeout=5)


def main():
    with tempfile.TemporaryDirectory(prefix='power-policy-test-') as directory:
        base = Path(directory)
        env = setup(base)
        test_modes(env, base)
        test_auto_and_toggle(env, base)
        test_charge_toggle(env, base)
        test_unplug_ends_charge_full(env, base)
    print('Power policy tests passed.')


if __name__ == '__main__':
    main()
