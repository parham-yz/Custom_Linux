#!/usr/bin/env python3
"""Verify obsidian-sleep-report: pairing suspends, spotting lid closures that stayed awake, drain maths."""
import importlib.machinery
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader('sleep_report', str(ROOT / 'dotfiles/.local/bin/obsidian-sleep-report'))
spec = importlib.util.spec_from_loader(loader.name, loader)
r = importlib.util.module_from_spec(spec)
loader.exec_module(r)

H = 3600


def test_intervals():
    events = [
        (1000, 'lid-closed', 'a'), (1010, 'sleep', 'a'),
        # logind flushes lid events at resume; they must not open an awake interval
        (10 * H, 'lid-closed', 'a'), (10 * H, 'wake', 'a'), (10 * H, 'lid-opened', 'a'),
        (11 * H, 'lid-closed', 'a'), (13 * H, 'lid-opened', 'a'),          # closed, never suspended
        (14 * H, 'lid-closed', 'a'), (14 * H + 60, 'lid-opened', 'a'),     # brief closure: ignored
        (15 * H, 'lid-closed', 'a'), (16 * H, 'sleep', 'a'),               # suspended an hour late
        (20 * H, 'sleep', 'b'),                                            # boot a ended asleep
        (30 * H, 'wake', 'b'),
    ]
    sleeps, awake = r.intervals(events)
    assert sleeps == [(1010, 10 * H), (16 * H, None), (20 * H, 30 * H)], sleeps
    assert awake == [(11 * H, 13 * H), (15 * H, 16 * H)], awake


def test_charge():
    history = [(0, 90.0, 'discharging'), (10 * H + 30, 70.0, 'discharging'), (11 * H, 100.0, 'charging')]
    assert r.charge_across(history, 1000, 10 * H) == (90.0, 70.0)
    assert r.charge_across(history, 1000, 5000) == (90.0, 90.0), 'no change recorded means no drop'
    assert r.charge_across(history, 11 * H + 10, 12 * H) is None, 'on AC'
    assert r.charge_across([], 1000, 2000) is None
    assert r.charge_across([(0, 50.0, 'discharging'), (2100, 60.0, 'charging')], 1000, 2000) is None


def test_report():
    events = [(1000, 'sleep', 'a'), (11 * H + 1000, 'wake', 'a'), (12 * H, 'lid-closed', 'a'), (14 * H, 'lid-opened', 'a')]
    charge = [(0, 80.0, 'discharging'), (11 * H + 1100, 58.0, 'discharging')]
    rate = [(12 * H + 60, 6.0, 'discharging'), (13 * H, 4.0, 'discharging')]
    text = r.report(7, events, charge, rate, 43.8, [('Hermes', 'sleep:handle-lid-switch', 'task')])
    assert '80% ->  58%' in text and ' 2.0 %/h' in text and '~0.88 W' in text, text
    assert 'above the usual floor' not in text
    assert 'averaging 5.0 W' in text
    assert 'Hermes: sleep:handle-lid-switch' in text
    heavy = r.report(7, events, [(0, 80.0, 'discharging'), (11 * H + 1100, 30.0, 'discharging')], [], 43.8, [])
    assert 'above the usual floor' in heavy and 'Current sleep blockers: none' in heavy


def test_blockers():
    reply = {'type': 'a(ssssuu)', 'data': [[
        ['sleep', 'NetworkManager', 'turn off networks', 'delay', 0, 1],
        ['idle:sleep:handle-lid-switch', 'Hermes active task', 'task', 'block', 1000, 2],
        ['idle', 'video', 'playing', 'block', 1000, 3],
    ]]}
    real = r.subprocess.run
    r.subprocess.run = lambda *a, **k: SimpleNamespace(stdout=json.dumps(reply))
    try:
        assert r.live_blockers() == [('Hermes active task', 'idle:sleep:handle-lid-switch', 'task')]
        r.subprocess.run = lambda *a, **k: SimpleNamespace(stdout='')
        assert r.live_blockers() is None
    finally:
        r.subprocess.run = real


def main():
    test_intervals()
    test_charge()
    test_report()
    test_blockers()
    print('Sleep report tests passed.')


if __name__ == '__main__':
    main()
