#!/usr/bin/env python3
"""Verify obsidian-idle-action: Efficient mode dims to 3% at 2 min and blanks at 3 min,
Full power keeps the old timings, and dimming restores the saved brightness."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
IDLE = ROOT / 'dotfiles/.local/bin/obsidian-idle-action'

BRIGHTNESSCTL = '''#!/bin/bash
# Stand-in for brightnessctl with a 509-step panel; state lives in $TEST_BRIGHTNESS.
args=(); for a in "$@"; do [[ "$a" == -q ]] && continue; args+=("$a"); done
set -- "${args[@]}"
[[ "$1" == -d ]] && shift 2
case "$1" in
  get) cat "$TEST_BRIGHTNESS" ;;
  max) echo 509 ;;
  set) v="$2"; if [[ "$v" == *% ]]; then v=$(( ${v%\\%} * 509 / 100 )); fi
       echo "$v" > "$TEST_BRIGHTNESS"; echo "brightness set $2" >> "$TEST_LOG" ;;
esac
'''
LOGGER = '#!/bin/bash\necho "$(basename "$0") $*" >> "$TEST_LOG"\n'


def setup(base):
    shims, local_bin = base / 'bin', base / '.local/bin'
    shims.mkdir()
    local_bin.mkdir(parents=True)
    for path, body in ((shims / 'brightnessctl', BRIGHTNESSCTL), (shims / 'swayidle', LOGGER),
                       (shims / 'playerctl', '#!/bin/bash\nexit 0\n'),
                       (local_bin / 'obsidian-auto-brightness', LOGGER), (local_bin / 'obsidian-hyprctl', LOGGER)):
        path.write_text(body)
        path.chmod(0o755)
    (base / 'state/obsidian-ember/power').mkdir(parents=True)
    (base / 'ac').write_text('0\n')
    (base / 'brightness').write_text('200\n')
    return {**os.environ, 'PATH': f'{shims}:/usr/bin:/bin', 'HOME': str(base), 'XDG_STATE_HOME': str(base / 'state'),
            'XDG_RUNTIME_DIR': str(base / 'run'), 'OBSIDIAN_AC_ONLINE_PATH': str(base / 'ac'),
            'TEST_LOG': str(base / 'log'), 'TEST_BRIGHTNESS': str(base / 'brightness')}


def run(env, *args):
    Path(env['TEST_LOG']).write_text('')
    subprocess.run(['bash', str(IDLE), *args], env=env, check=True, timeout=20)
    return Path(env['TEST_LOG']).read_text()


def main():
    with tempfile.TemporaryDirectory(prefix='idle-dim-test-') as directory:
        base = Path(directory)
        env = setup(base)
        mode = base / 'state/obsidian-ember/power/mode'

        mode.write_text('efficient\n')
        log = run(env, 'daemon')
        assert 'dim resume' in log and 'undim' in log, log
        words = next(l for l in log.splitlines() if l.startswith('swayidle')).split()
        def after(action):
            return int(words[[i for i, w in enumerate(words) if w.endswith('obsidian-idle-action') and
                              i + 1 < len(words) and words[i + 1] == action][0] - 1])
        assert (after('dim'), after('screen-off'), after('suspend')) == (120, 180, 600), words

        mode.write_text('full\n')
        log = run(env, 'daemon')
        assert ' dim ' not in log + ' '
        words = next(l for l in log.splitlines() if l.startswith('swayidle')).split()
        assert (after('screen-off'), after('suspend')) == (120, 600), 'Full power on battery keeps the old timings'
        (base / 'ac').write_text('1\n')
        words = next(l for l in run(env, 'daemon').splitlines() if l.startswith('swayidle')).split()
        assert (after('screen-off'), after('suspend')) == (300, 10800), 'Full power on AC keeps the old timings'

        log = run(env, 'dim')
        assert (base / 'brightness').read_text().strip() == '15', 'dims to 3% of 509'
        assert 'obsidian-auto-brightness pause 86400' in log, 'automatic brightness is paused while dim'
        run(env, 'dim')
        assert (base / 'run/obsidian-idle/dim-saved-brightness').read_text().strip() == '200', 'a second dim keeps the saved level'
        log = run(env, 'undim')
        assert (base / 'brightness').read_text().strip() == '200' and 'obsidian-auto-brightness pause 0' in log
        assert not (base / 'run/obsidian-idle/dim-saved-brightness').exists()
        assert run(env, 'undim') == '', 'undim without a saved level does nothing'

        (base / 'brightness').write_text('10\n')
        run(env, 'dim')
        assert (base / 'brightness').read_text().strip() == '10', 'already dimmer than 3%: unchanged'

        (base / 'brightness').write_text('300\n')
        (base / 'state/obsidian-ember/toggles').mkdir(parents=True)
        (base / 'state/obsidian-ember/toggles/inhibit.pid').write_text(f'{os.getpid()}\n')
        run(env, 'dim')
        assert (base / 'brightness').read_text().strip() == '300', 'Keep awake prevents dimming'
        (base / 'state/obsidian-ember/toggles/inhibit.pid').unlink()

        run(env, 'dim')
        mode.write_text('efficient\n')
        log = run(env, 'daemon')
        assert (base / 'brightness').read_text().strip() == '300', 'a restart while dim restores brightness'
        assert 'obsidian-hyprctl dispatch dpms on' in log, 'a restart turns a blanked screen back on'
    print('Idle dim tests passed.')


if __name__ == '__main__':
    main()
