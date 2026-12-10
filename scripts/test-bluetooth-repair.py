#!/usr/bin/env python3
"""Exercise obsidian-bluetooth-repair against an interactive fake bluetoothctl."""
import os
from pathlib import Path
import subprocess
import tempfile

SCRIPT = Path(__file__).resolve().parents[1] / 'dotfiles/.local/bin/obsidian-bluetooth-repair'
MAC = '38:09:FB:1D:1F:3A'

FAKE_BLUETOOTHCTL = r'''#!/usr/bin/env python3
import os, pathlib, sys, time
f = pathlib.Path(os.environ['FIXTURE'])
def log(text):
    with (f / 'commands').open('a') as out: out.write(text + '\n')
def state(name, default='no'):
    p = f / name
    return p.read_text() if p.exists() else default
MAC = '38:09:FB:1D:1F:3A'
args = sys.argv[1:]
if args:
    log(' '.join(args))
    if args[0] == 'show': print('Controller 11:22:33:44:55:66\n\tPowered: yes')
    elif args[0] == 'devices' and state('known') == 'yes': print(f'Device {MAC} Parham’s Magic Keyboard')
    elif args[0] == 'remove': (f / 'known').write_text('no'); (f / 'paired').write_text('no')
    elif args[0] == 'info':
        print(f'Device {MAC} (public)\n\tPaired: {state("paired")}\n\tConnected: {state("connected")}')
        print('\tBattery Percentage: 0x4b (75)')
    sys.exit(0)
fails = int(os.environ.get('CONNECT_FAILS', '0'))
mode = os.environ.get('PAIR_MODE', 'confirm')
def emit(text, end='\n'):
    sys.stdout.write('\x1b[0;94m[bluetooth]\x1b[0m# ' + text + end); sys.stdout.flush()
for line in sys.stdin:
    cmd = line.strip()
    log('> ' + cmd)
    if cmd == 'scan on' and os.environ.get('APPEARS', '1') == '1':
        time.sleep(0.2)
        emit(f'[\x1b[0;92mNEW\x1b[0m] Device AA:AA:AA:AA:AA:AA Some Speaker')
        emit(f'[\x1b[0;92mNEW\x1b[0m] Device {MAC} Parham’s Magic Keyboard')
    elif cmd == f'pair {MAC}':
        if mode == 'confirm': emit('[agent] Confirm passkey 634292 (yes/no): ', end='')
        elif mode == 'pin': emit('[agent] Enter PIN code: ', end='')
        elif mode == 'display': emit('[agent] Passkey: 123456'); emit('Pairing successful'); (f / 'paired').write_text('yes')
        elif mode == 'fail': emit('Failed to pair: org.bluez.Error.AuthenticationFailed')
    elif cmd == 'yes' or (mode == 'pin' and cmd.isdigit()):
        (f / 'paired').write_text('yes'); emit('Pairing successful')
    elif cmd == f'connect {MAC}':
        n = int(state('connect_calls', '0')) + 1
        (f / 'connect_calls').write_text(str(n))
        if n <= fails:
            emit('Failed to connect: org.bluez.Error.Failed br-connection-create-socket')
        else:
            (f / 'connected').write_text('yes'); emit('Connection successful')
    elif cmd == 'quit':
        break
'''


def run(known=True, **env_overrides):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / 'bin').mkdir()
        (root / 'known').write_text('yes' if known else 'no')
        (root / 'paired').write_text('yes' if known else 'no')
        mocks = {'bluetoothctl': FAKE_BLUETOOTHCTL,
                 'systemctl': '#!/bin/sh\nexit 0\n',
                 'notify-send': '#!/bin/sh\nprintf "%s\\n" "$*" >> "$FIXTURE/notices"\n'}
        for name, body in mocks.items():
            path = root / 'bin' / name
            path.write_text(body)
            path.chmod(0o755)
        env = dict(os.environ, FIXTURE=str(root), PATH=f'{root}/bin:/usr/bin:/bin', **env_overrides)
        result = subprocess.run(['/usr/bin/python3', str(SCRIPT), '--wait', '3'], env=env,
                                capture_output=True, text=True, timeout=20)
        read = lambda name: (root / name).read_text() if (root / name).exists() else ''
        return result, read('commands'), read('notices'), read('connected')


result, commands, notices, connected = run()
assert result.returncode == 0, result.stdout + result.stderr
assert f'remove {MAC}' in commands, commands
order = [line for line in commands.splitlines() if line.startswith('> ')]
assert order.index(f'> pair {MAC}') < order.index('> yes') < order.index(f'> trust {MAC}') < order.index(f'> connect {MAC}'), order
assert 'pair AA:AA' not in commands, 'paired the wrong device'
assert connected == 'yes' and 'is connected' in result.stdout and 'Battery: 75%' in result.stdout, result.stdout
assert 'Bluetooth connected' in notices
print('PASS: forgets the stale pairing, then pairs, confirms, trusts and connects only the keyboard')

result, commands, *_ = run(known=False, CONNECT_FAILS='2')
assert result.returncode == 0, result.stdout + result.stderr
assert 'remove' not in commands and commands.count(f'> connect {MAC}') == 3, commands
print('PASS: an unknown keyboard is found by name and refused connections are retried')

result, commands, *_ = run(CONNECT_FAILS='9')
assert result.returncode == 1 and 'refused to connect' in result.stdout, result.stdout
assert commands.count(f'> connect {MAC}') == 4, commands
print('PASS: gives up after four refused connections with a clear explanation')

result, commands, *_ = run(PAIR_MODE='pin')
assert result.returncode == 0, result.stdout + result.stderr
pin = next(line[2:] for line in commands.splitlines() if line[2:].isdigit())
assert len(pin) == 6 and f'Type {pin} on the keyboard' in result.stdout, result.stdout
print('PASS: legacy PIN pairing tells the user which random PIN to type')

result, _, _, _ = run(PAIR_MODE='display')
assert result.returncode == 0 and 'Type 123456 on the keyboard' in result.stdout, result.stdout
print('PASS: a displayed passkey is shown to the user')

result, commands, notices, _ = run(PAIR_MODE='fail')
assert result.returncode == 1 and 'Pairing failed' in result.stdout and 'connect' not in commands, result.stdout
assert 'Bluetooth pairing failed' in notices
print('PASS: a pairing failure stops before trusting or connecting')

result, commands, *_ = run(APPEARS='0')
assert result.returncode == 1 and 'did not appear' in result.stdout, result.stdout
print('PASS: times out with instructions when the keyboard never appears')
